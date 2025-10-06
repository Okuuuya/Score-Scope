import customtkinter as ctk
from tkinter import messagebox


class SummaryPdfSaver(ctk.CTkToplevel):
    def __init__(self, master, summary_ctrl, plot_panel, dataset):
        super().__init__(master)
        self.title("Save Summary PDF")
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
        self._summary_ctrl = summary_ctrl
        self._plot_panel = plot_panel
        self._dataset = dataset
        self._students = self._summary_ctrl.list_students()
        names = [name for _sid, name in self._students]
        # Current selected name default (if available)
        default_name = ''
        try:
            # Try infer from master if it has selected student id
            sel_id = getattr(master, 'selected_student', None)
            if sel_id is not None:
                # map id to name
                for sid, nm in self._students:
                    if str(sid) == str(sel_id):
                        default_name = nm
                        break
        except Exception:
            pass
        if not default_name and names:
            default_name = names[0]

        self.name_var = ctk.StringVar(value=default_name)

        body = ctk.CTkFrame(self)
        body.pack(fill='both', expand=True, padx=12, pady=12)
        row = ctk.CTkFrame(body)
        row.pack(fill='x', pady=6)
        ctk.CTkLabel(row, text='Student').pack(side='left')
        self.selector = ctk.CTkOptionMenu(row, values=names or [''], variable=self.name_var, corner_radius=0)
        self.selector.pack(side='left', padx=8)

        btns = ctk.CTkFrame(body)
        btns.pack(fill='x', pady=12)
        ctk.CTkButton(btns, text='Save', corner_radius=0, command=self._on_save).pack(side='left', padx=6)
        ctk.CTkButton(btns, text='Close', corner_radius=0, command=self.destroy).pack(side='left', padx=6)

        note = ("This will save a multi-page PDF with:\n"
                "1) Stacked bars by difficulty, problem_type, field (3 pages)\n"
                "2) Per-problem bars\n"
                "3) Heatmap (student only)\n"
                "4) Table\n"
                "5) Comment")
        ctk.CTkLabel(body, text=note, justify='left').pack(fill='x')

        self.geometry('420x200')

    def _on_save(self):
        name = self.name_var.get().strip()
        if not name:
            messagebox.showinfo('Save Summary PDF', 'Please select a student.'); return
        try:
            student_id = self._summary_ctrl.find_student_id_by_name(name)
            if student_id is None:
                raise ValueError('Could not find student ID for the selected name.')
            stack_by = getattr(self._plot_panel, 'stack_by', 'difficulty')
            value_mode = getattr(self._plot_panel, 'value_mode', 'total')
            color_by = getattr(self._plot_panel, 'color_by', 'difficulty')
            out_path = self._summary_ctrl.save_summary_pdf(
                student_id, stack_by=stack_by, value_mode=value_mode, color_by=color_by
            )
            messagebox.showinfo('Save Summary PDF', f'Saved to:\n{out_path}')
        except Exception as e:
            messagebox.showerror('Save Summary PDF', str(e))
