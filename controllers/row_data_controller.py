from typing import Callable
from models.grade_dataset import GradeDataset


class RowDataController:
    """Coordinates Row Data Viewer interactions: apply edits, save, and notify UI."""

    def __init__(self, dataset: GradeDataset, on_data_changed: Callable[[], None], save_after_edit: bool = True):
        self.dataset = dataset
        self.on_data_changed = on_data_changed
        self.save_after_edit = save_after_edit

    def apply_edit(self, problem_label: str, student_name: str, new_score: float):
        self.dataset.update_score(problem_label, student_name, new_score)
        if self.save_after_edit:
            # Save back to same CSV in wide format
            self.dataset.save_to_csv(self.dataset.file_path, wide=True)
        # Notify main UI (table/figures) to refresh
        if self.on_data_changed:
            self.on_data_changed()
