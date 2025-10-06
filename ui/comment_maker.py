import customtkinter as ctk


class CommentMaker(ctk.CTkToplevel):
    """A simple page to write and save comments for a selected student (session-only)."""

    def __init__(self, master, controller):
        super().__init__(master)
        self.title("Comment Maker")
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
        self.textbox = None
        self._build_ui()

    def _build_ui(self):
        self.geometry("700x500")
        container = ctk.CTkFrame(self)
        container.pack(fill='both', expand=True, padx=12, pady=12)
        # Student selector
        names = self.controller.list_student_names()
        if names:
            self.student_var.set(names[0])
        ctk.CTkLabel(container, text="Student").pack(anchor='w')
        option = ctk.CTkOptionMenu(container, values=names, variable=self.student_var, corner_radius=0, command=self._on_student_change)
        option.pack(fill='x', pady=6)
        # Text area
        ctk.CTkLabel(container, text="Comment").pack(anchor='w', pady=(8, 0))
        self.textbox = ctk.CTkTextbox(container, height=320)
        self.textbox.pack(fill='both', expand=True)
        # Buttons
        btns = ctk.CTkFrame(container)
        btns.pack(fill='x', pady=8)
        save_btn = ctk.CTkButton(btns, text="Save", corner_radius=0, command=self._on_save)
        save_btn.pack(side='right')
        # Load initial
        self._load_current_comment()

    def _on_student_change(self, *_):
        self._load_current_comment()

    def _load_current_comment(self):
        name = self.student_var.get()
        text = self.controller.get_comment(name) if name else ''
        self.textbox.delete('1.0', 'end')
        if text:
            self.textbox.insert('1.0', text)

    def _on_save(self):
        name = self.student_var.get()
        text = self.textbox.get('1.0', 'end').rstrip()
        if name:
            self.controller.save_comment(name, text)
        # Optional small feedback
        try:
            self.title(f"Comment Maker - Saved for {name}")
        except Exception:
            pass
