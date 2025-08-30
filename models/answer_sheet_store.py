from typing import Dict, Optional


class AnswerSheetStore:
    """Session-scoped store for answer sheet PDF paths and project directory."""

    def __init__(self) -> None:
        self._project_dir: Optional[str] = None
        self._pdf_by_student: Dict[str, str] = {}

    # Project directory
    def set_project_dir(self, path: str) -> None:
        self._project_dir = path

    def get_project_dir(self) -> Optional[str]:
        return self._project_dir

    # PDF path mapping
    def set_pdf_path(self, student_name: str, pdf_path: str) -> None:
        self._pdf_by_student[str(student_name)] = pdf_path

    def get_pdf_path(self, student_name: str) -> Optional[str]:
        return self._pdf_by_student.get(str(student_name))

    def all_mappings(self) -> Dict[str, str]:
        return dict(self._pdf_by_student)

    # --- persistence helpers ---
    def set_pdf_map(self, m: Dict[str, str]) -> None:
        self._pdf_by_student = dict(m or {})

    def get_pdf_map(self) -> Dict[str, str]:
        return dict(self._pdf_by_student)
