from typing import Dict


class CommentStore:
    """In-memory store for per-student comments (lifetime of the app session)."""

    def __init__(self):
        self._comments: Dict[str, str] = {}

    def get(self, student_name: str) -> str:
        return self._comments.get(str(student_name), '')

    def set(self, student_name: str, comment: str) -> None:
        self._comments[str(student_name)] = comment or ''

    def clear(self) -> None:
        self._comments.clear()

    # --- persistence helpers ---
    def to_dict(self) -> Dict[str, str]:
        return dict(self._comments)

    def load_dict(self, data: Dict[str, str]) -> None:
        self._comments = dict(data or {})
