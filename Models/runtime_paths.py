"""Path helpers that work both from source and from a PyInstaller build.

Read-only assets (images, fonts, the master DWG) resolve against the bundle,
while the quotation database must live next to the executable so it survives
application updates.
"""

import sys
from pathlib import Path


def is_frozen() -> bool:
    """True when running from a PyInstaller-built executable."""
    return bool(getattr(sys, "frozen", False))


def source_root() -> Path:
    """Project root while running from source, or the PyInstaller resource root."""
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)).resolve()

    here = Path(__file__).resolve()
    if here.parent.name.lower() == "models":
        return here.parent.parent
    return here.parent


def writable_root() -> Path:
    """Folder the app can safely write to (database, exports, logs)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return source_root()


def resource_path(*parts: str) -> Path:
    """Absolute path to a read-only bundled resource."""
    return source_root().joinpath(*parts)


def user_data_path(*parts: str) -> Path:
    """Absolute path to a writable user-data file."""
    return writable_root().joinpath(*parts)
