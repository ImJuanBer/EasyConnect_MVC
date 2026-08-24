"""Saving, loading and deleting projects stored in SQLite.

A project is identified by its Sales Order number and holds a complete snapshot
of the form, so the Project data panel is the record itself.
"""

from PyQt6.QtWidgets import QMessageBox

from Models.ct_quote_db import CTQuoteDB
from Models.field_map import apply_payload, collect_payload


class QuoteControllerMixin:
    def init_quote_db(self):
        """Open (and create on first run) the project database."""
        try:
            self.quote_db = CTQuoteDB()
            self.quote_db_error = ""
        except Exception as error:  # noqa: BLE001 - the app must still open
            self.quote_db = None
            self.quote_db_error = str(error)

    def refresh_saved_projects(self, keep_current: str = ""):
        """Repaint the saved-project selector from the database."""
        if self.quote_db is None or not hasattr(self.view, "set_saved_projects"):
            return

        self.view.set_saved_projects(self.quote_db.list_project_numbers(), keep_current)

    def _require_db(self) -> bool:
        if self.quote_db is not None:
            return True

        self.view.pop_up(
            f"The project database is unavailable.\n\n{self.quote_db_error}", "Error"
        )
        return False

    # ------------------------------------------------------------------
    # Commands
    # ------------------------------------------------------------------
    def save_current_project(self):
        """Store the whole form under the SO number currently in the form."""
        if not self._require_db():
            return None

        project_no = self.view.i_so.text().strip()
        if not project_no:
            self.view.pop_up(
                "Enter a Sales Order number before saving the project.", "Missing data"
            )
            self.view.i_so.setFocus()
            return None

        # Overwriting an existing project silently would destroy work.
        if self.quote_db.project_exists(project_no):
            confirm = QMessageBox.question(
                self.view,
                "Overwrite project",
                f"SO {project_no} is already saved.\n\nOverwrite it with the current data?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if confirm != QMessageBox.StandardButton.Yes:
                return None

        try:
            project_id = self.quote_db.save_project(project_no, collect_payload(self.view))
        except Exception as error:  # noqa: BLE001
            self.view.pop_up(f"The project could not be saved.\n\n{error}", "Error")
            return None

        self.refresh_saved_projects(keep_current=project_no)
        self.view.show_status(f"Project SO {project_no} saved.")
        return project_id

    def load_selected_project(self):
        """Replace the form contents with the selected saved project."""
        if not self._require_db():
            return False

        project_no = self.view.selected_project_no()
        if not project_no:
            self.view.pop_up("There is no saved project selected.", "Nothing to load")
            return False

        project = self.quote_db.get_project(project_no)
        if not project:
            self.view.pop_up(f"SO {project_no} is no longer in the database.", "Not found")
            self.refresh_saved_projects()
            return False

        skipped = apply_payload(self.view, project.get("payload", {}))
        self.run_all()
        self.refresh_saved_projects(keep_current=project_no)

        if skipped:
            self.view.show_status(
                f"Loaded SO {project_no} with {len(skipped)} field(s) missing from the saved data."
            )
        else:
            self.view.show_status(f"Loaded project SO {project_no}.")
        return True

    def delete_selected_project(self) -> bool:
        """Delete the selected project after confirmation."""
        if not self._require_db():
            return False

        project_no = self.view.selected_project_no()
        if not project_no:
            self.view.pop_up("There is no saved project selected.", "Nothing to delete")
            return False

        confirm = QMessageBox.question(
            self.view,
            "Delete project",
            f"Delete the saved project SO {project_no}?\n\nThis cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return False

        deleted = self.quote_db.delete_project(project_no)
        self.refresh_saved_projects()

        if deleted:
            self.view.show_status(f"Project SO {project_no} deleted.")
        return deleted

    def new_project(self) -> bool:
        """Clear every CT family and the order number to start from scratch."""
        confirm = QMessageBox.question(
            self.view,
            "New project",
            "Clear the form to start a new project?\n\nUnsaved changes will be lost.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return False

        self.view.i_so.clear()
        for prefix in ("CTH", "CTX", "CTT"):
            self._reset_one_ct_family(prefix)

        self.view.i_so.setFocus()
        self.view.show_status("New project. Enter a Sales Order number.")
        return True
