"""SQLite storage for CT projects.

One row per project, identified by its Sales Order number. The row holds a full
snapshot of the form as JSON rather than one column per field, so adding or
removing form fields later never breaks previously saved work; `schema_version`
records which layout produced each row.
"""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime

try:
    from Models.runtime_paths import user_data_path
except ImportError:  # flat-file execution
    from runtime_paths import user_data_path

SCHEMA_VERSION = 1
DB_FILENAME = "ct_projects.db"


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class CTQuoteDB:
    """CRUD access to the saved projects."""

    def __init__(self, db_path=None):
        self.db_path = str(db_path) if db_path else str(user_data_path(DB_FILENAME))
        self._init_schema()

    # ------------------------------------------------------------------
    # Infrastructure
    # ------------------------------------------------------------------
    @contextmanager
    def _connect(self):
        """Open a connection, commit on success, and always close it.

        `with sqlite3.connect(...)` only manages the transaction; without an
        explicit close the file stays locked on Windows.
        """
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _init_schema(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    id             INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_no     TEXT NOT NULL UNIQUE,
                    payload_json   TEXT NOT NULL,
                    schema_version INTEGER NOT NULL DEFAULT 1,
                    created_at     TEXT NOT NULL,
                    updated_at     TEXT NOT NULL
                )
                """
            )

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------
    def list_projects(self) -> list[dict]:
        """Saved projects, most recently updated first (no payloads loaded)."""
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, project_no, schema_version, created_at, updated_at
                FROM projects
                ORDER BY updated_at DESC, project_no ASC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def list_project_numbers(self) -> list[str]:
        return [str(row["project_no"]) for row in self.list_projects()]

    def get_project(self, project_no: str) -> dict | None:
        """One project with its payload already deserialised."""
        project_no = str(project_no or "").strip()
        if not project_no:
            return None

        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM projects WHERE project_no = ?", (project_no,)
            ).fetchone()

        if not row:
            return None

        project = dict(row)
        try:
            project["payload"] = json.loads(project.get("payload_json") or "{}")
        except (TypeError, ValueError):
            project["payload"] = {}
        return project

    def project_exists(self, project_no: str) -> bool:
        return self.get_project(project_no) is not None

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------
    def save_project(self, project_no: str, payload: dict) -> int:
        """Insert the project, or overwrite it when the SO already exists."""
        project_no = str(project_no or "").strip()
        if not project_no:
            raise ValueError("A Sales Order number is required.")

        payload_json = json.dumps(payload or {}, ensure_ascii=False)
        timestamp = _now()

        with self._connect() as connection:
            existing = connection.execute(
                "SELECT id FROM projects WHERE project_no = ?", (project_no,)
            ).fetchone()

            if existing:
                project_id = int(existing["id"])
                connection.execute(
                    """
                    UPDATE projects
                    SET payload_json = ?, schema_version = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (payload_json, SCHEMA_VERSION, timestamp, project_id),
                )
                return project_id

            cursor = connection.execute(
                """
                INSERT INTO projects (project_no, payload_json, schema_version,
                                      created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (project_no, payload_json, SCHEMA_VERSION, timestamp, timestamp),
            )
            return int(cursor.lastrowid)

    def delete_project(self, project_no: str) -> bool:
        project_no = str(project_no or "").strip()
        if not project_no:
            return False

        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM projects WHERE project_no = ?", (project_no,)
            )
            return cursor.rowcount > 0

    def duplicate_project(self, source_project_no: str, new_project_no: str) -> int:
        """Copy one project's data onto a new Sales Order number."""
        source = self.get_project(source_project_no)
        if not source:
            raise ValueError("The project to duplicate no longer exists.")

        new_project_no = str(new_project_no or "").strip()
        if self.project_exists(new_project_no):
            raise ValueError(f"SO {new_project_no} already exists.")

        return self.save_project(new_project_no, source.get("payload", {}))
