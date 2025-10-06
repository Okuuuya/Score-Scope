import tkinter.filedialog as fd

from models.grade_dataset import GradeDataset

class FileController:
    """Handles file import and notifies listeners."""
    def __init__(self, dataset: GradeDataset, on_loaded):
        self.dataset = dataset
        self.on_loaded = on_loaded  # callback(file_path)

    def import_csv(self):
        path = fd.askopenfilename(
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            title="Import CSV file"
        )
        if path:
            try:
                self.dataset.load_csv(path)
                self.on_loaded(path)
            except Exception as e:
                from tkinter import messagebox
                messagebox.showerror("Import Error", str(e))
