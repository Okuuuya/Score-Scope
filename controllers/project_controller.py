import os
import tkinter.filedialog as fd
from tkinter import messagebox

from models.grade_dataset import GradeDataset
from models.comment_store import CommentStore
from models.answer_sheet_store import AnswerSheetStore
from models.project_store import ProjectStore


class ProjectController:
    def __init__(self, dataset: GradeDataset, comment_store: CommentStore, answer_store: AnswerSheetStore, on_loaded_callback):
        self.dataset = dataset
        self.comment_store = comment_store
        self.answer_store = answer_store
        self.on_loaded_callback = on_loaded_callback

    def save_project(self):
        proj = self.answer_store.get_project_dir()
        if not proj:
            messagebox.showerror("Save Project", "Please set Project Directry first.")
            return
        path = fd.asksaveasfilename(
            title="Save Project As",
            initialdir=proj,
            defaultextension=".scproject",
            filetypes=[("Score Scope Project", "*.scproject")],
            confirmoverwrite=True,
        )
        if not path:
            return
        payload = ProjectStore.build_snapshot(self.dataset, self.comment_store, self.answer_store)
        ProjectStore.save_scproject(path, payload)
        messagebox.showinfo("Save Project", f"Saved: {path}")

    def open_project(self):
        initial = self.answer_store.get_project_dir() or os.path.expanduser("~")
        path = fd.askopenfilename(
            title="Open Project",
            initialdir=initial,
            filetypes=[("Score Scope Project", "*.scproject")],
        )
        if not path:
            return
        payload = ProjectStore.load_scproject(path)
        ProjectStore.apply_snapshot(self.dataset, self.comment_store, self.answer_store, payload)
        # notify UI to refresh
        try:
            self.on_loaded_callback(f"[project] {path}")
        except Exception:
            self.on_loaded_callback()
        messagebox.showinfo("Open Project", f"Loaded: {path}")

    def open_project_path(self, path: str):
        """Open a project from a given .scproject file path without dialog.

        This enables command-line/file-association based opening.
        """
        try:
            if not path:
                messagebox.showerror("Open Project", "No path provided.")
                return
            if not os.path.exists(path):
                messagebox.showerror("Open Project", f"Not found: {path}")
                return
            payload = ProjectStore.load_scproject(path)
            ProjectStore.apply_snapshot(self.dataset, self.comment_store, self.answer_store, payload)
            try:
                self.on_loaded_callback(f"[project] {path}")
            except Exception:
                self.on_loaded_callback()
            messagebox.showinfo("Open Project", f"Loaded: {path}")
        except Exception as e:
            messagebox.showerror("Open Project", f"Failed to open project:\n{e}")
