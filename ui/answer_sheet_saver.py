import customtkinter as ctk


class AnswerSheetSaver(ctk.CTkToplevel):
    def __init__(self, master, controller):
        super().__init__(master)
        self.title("Answer Sheet Saver")
        # apply icon
        try:
            from utils.window_icon import apply_app_icon
            apply_app_icon(self)
        except Exception:
            pass
        try:
            self.lift(); self.attributes('-topmost', True); self.focus_force()
        except Exception:
            pass
        self.controller = controller
        self.student_var = ctk.StringVar(value='')
        self.path_var = ctk.StringVar(value='')
        self._build_ui()

    def _build_ui(self):
        self.geometry("650x260")
        base = ctk.CTkFrame(self)
        base.pack(fill='both', expand=True, padx=12, pady=12)
        # Project directory selection
        proj_row = ctk.CTkFrame(base)
        proj_row.pack(fill='x', pady=(0, 8))
        ctk.CTkButton(proj_row, text="Project Directory", corner_radius=0, command=self.controller.choose_project_directory).pack(side='left')
        # Student selector
        names = self.controller.list_student_names()
        if names:
            self.student_var.set(names[0])
        ctk.CTkLabel(base, text="Student").pack(anchor='w')
        ctk.CTkOptionMenu(base, values=names, variable=self.student_var, corner_radius=0).pack(fill='x', pady=(0, 8))
        # Select PDF
        file_row = ctk.CTkFrame(base)
        file_row.pack(fill='x', pady=(0, 8))
        def choose_file():
            p = self.controller.choose_pdf_for_student(self.student_var.get())
            if p:
                self.path_var.set(p)
        ctk.CTkButton(file_row, text="Choose PDF", corner_radius=0, command=choose_file).pack(side='left')
        ctk.CTkEntry(file_row, textvariable=self.path_var, width=420).pack(side='left', padx=8)
        # Save copy to project
        def do_copy():
            try:
                dest = self.controller.copy_pdf_to_project(self.student_var.get())
                self.title(f"Answer Sheet Saver - Saved: {dest}")
            except Exception as e:
                from tkinter import messagebox
                messagebox.showerror("Copy Error", str(e))
        ctk.CTkButton(base, text="Copy to Project (name.pdf)", corner_radius=0, command=do_copy).pack(anchor='e')
