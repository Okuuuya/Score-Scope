from models.comment_store import CommentStore
from models.grade_dataset import GradeDataset


class CommentController:
    """Handles reading/writing comments for students in the current session."""

    def __init__(self, dataset: GradeDataset, store: CommentStore):
        self.dataset = dataset
        self.store = store

    def list_student_names(self):
        if self.dataset.df is None or self.dataset.df.empty:
            return []
        return sorted(self.dataset.df['Name'].astype(str).unique().tolist())

    def get_comment(self, student_name: str) -> str:
        return self.store.get(student_name)

    def save_comment(self, student_name: str, text: str) -> None:
        self.store.set(student_name, text)
