import os
import shutil
import webbrowser
import tkinter.filedialog as fd
from tkinter import messagebox

from models.answer_sheet_store import AnswerSheetStore
from models.grade_dataset import GradeDataset


class AnswerSheetController:
    def __init__(self, dataset: GradeDataset, store: AnswerSheetStore):
        self.dataset = dataset
        self.store = store

    def choose_project_directory(self):
        path = fd.askdirectory(title="Select Project Directory")
        if path:
            self.store.set_project_dir(path)
            messagebox.showinfo("Project Directory", f"Set to: {path}")

    def list_student_names(self):
        if self.dataset.df is None or self.dataset.df.empty:
            return []
        return sorted(self.dataset.df['Name'].astype(str).unique().tolist())

    def choose_pdf_for_student(self, student_name: str) -> str:
        file = fd.askopenfilename(title="Select PDF", filetypes=[("PDF", "*.pdf")])
        if file:
            self.store.set_pdf_path(student_name, file)
        return file or ""

    def copy_pdf_to_project(self, student_name: str) -> str:
        proj = self.store.get_project_dir()
        pdf = self.store.get_pdf_path(student_name)
        if not proj:
            raise ValueError("Project directory not set.")
        if not pdf or not os.path.isfile(pdf):
            raise ValueError("PDF file not selected or not found.")
        os.makedirs(proj, exist_ok=True)
        dest = os.path.join(proj, f"{student_name}.pdf")
        shutil.copy2(pdf, dest)
        return dest

    def open_pdf_for_student(self, student_name: str):
        # Prefer copied file in project dir; fallback to original mapping
        proj = self.store.get_project_dir()
        candidate = None
        if proj:
            p = os.path.join(proj, f"{student_name}.pdf")
            if os.path.isfile(p):
                candidate = p
        if not candidate:
            candidate = self.store.get_pdf_path(student_name)
        if not candidate or not os.path.isfile(candidate):
            raise ValueError("No PDF found for this student. Please set it via Answer Sheet Saver.")
        # Open with system default viewer
        webbrowser.open(candidate)
