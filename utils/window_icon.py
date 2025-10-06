from pathlib import Path


def _project_root() -> Path:
    try:
        # utils/ -> project root
        return Path(__file__).resolve().parent.parent
    except Exception:
        return Path.cwd()


def get_icon_path() -> Path | None:
    root = _project_root()
    icon = root / "score-scope.ico"
    return icon if icon.exists() else None


def apply_app_icon(window) -> bool:
    """Try to apply the app icon to a given Tk/CTk window.

    Returns True if applied, else False.
    """
    try:
        icon = get_icon_path()
        if icon is not None:
            # On Windows, .ico is supported by iconbitmap
            window.iconbitmap(str(icon))
            return True
    except Exception:
        pass
    return False
