import customtkinter as ctk


class AnswerSheetViewer(ctk.CTkToplevel):
    def __init__(self, master, controller):
        super().__init__(master)
        self.title("Answer Sheet Viewer")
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
        self._build_ui()

    def _build_ui(self):
        self.geometry("520x180")
        base = ctk.CTkFrame(self)
        base.pack(fill='both', expand=True, padx=12, pady=12)
        names = self.controller.list_student_names()
        if names:
            self.student_var.set(names[0])
        ctk.CTkLabel(base, text="Student").pack(anchor='w')
        ctk.CTkOptionMenu(base, values=names, variable=self.student_var, corner_radius=0).pack(fill='x', pady=(0, 12))
        def open_pdf():
            try:
                self.controller.open_pdf_for_student(self.student_var.get())
            except Exception as e:
                from tkinter import messagebox
                messagebox.showerror("Open Error", str(e))
        ctk.CTkButton(base, text="Open PDF", corner_radius=0, command=open_pdf).pack(anchor='e')
