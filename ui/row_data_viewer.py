import customtkinter as ctk
from tkinter import ttk
import tkinter as tk

from typing import List


class RowDataViewer(ctk.CTkToplevel):
    """Editable table of raw scores: rows=problems, columns=students."""

    def __init__(self, master, dataset, controller):
        super().__init__(master)
        self.title("Row Data Viewer")
        # apply icon
        try:
            from utils.window_icon import apply_app_icon
            apply_app_icon(self)
        except Exception:
            pass
        # Ensure on top
        try:
            self.lift()
            self.attributes('-topmost', True)
            self.focus_force()
        except Exception:
            pass
        self.dataset = dataset
        self.controller = controller
        self.tree = None
        self._build_ui()
        self._load_data()

    def _build_ui(self):
        self.geometry("1200x700")
        # Use grid to place tree and scrollbars reliably
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        frame = ctk.CTkFrame(self)
        frame.grid(row=0, column=0, sticky='nsew')
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)
        cols: List[str] = []  # set later
        self.tree = ttk.Treeview(frame, columns=cols, show='headings')
        vsb = ttk.Scrollbar(frame, orient='vertical', command=self.tree.yview)
        hsb = ttk.Scrollbar(frame, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        # Bind double click for editing
        self.tree.bind('<Double-1>', self._on_double_click)

    def _load_data(self):
        df = self.dataset.df
        if df is None or df.empty:
            return
        # Determine student columns
        students = sorted(df['Name'].astype(str).unique().tolist())
        # Prepare wide-like table: question_number + students
        pivot = df.pivot_table(index='ProblemLabel', columns='Name', values='Score', aggfunc='sum', fill_value=0).reset_index()
        cols = ['ProblemLabel'] + students
        self.tree['columns'] = cols
        for c in cols:
            self.tree.heading(c, text=c)
            # Disable stretch so total width can exceed widget -> horizontal scrollbar shows
            self.tree.column(c, width=120, anchor='center', stretch=False)
        # Insert rows
        for _, row in pivot.iterrows():
            values = [row['ProblemLabel']] + [row.get(s, 0) for s in students]
            self.tree.insert('', 'end', values=values)

    def _on_double_click(self, event):
        # Identify cell
        region = self.tree.identify('region', event.x, event.y)
        if region != 'cell':
            return
        row_id = self.tree.identify_row(event.y)
        col_id = self.tree.identify_column(event.x)  # like '#1', '#2', ...
        if not row_id or not col_id:
            return
        col_idx = int(col_id[1:]) - 1
        cols = self.tree['columns']
        col_name = cols[col_idx]
        if col_name == 'ProblemLabel':
            return  # non-editable
        # Get current value and bbox
        # Use bbox with the actual column name for accurate geometry
        x, y, w, h = self.tree.bbox(row_id, col_name)
        if x is None:
            return
        old = self.tree.set(row_id, col_name)
        # Use standard tkinter Entry to match Treeview row height precisely
        entry = tk.Entry(self.tree)
        entry.insert(0, str(old))
        entry.place(x=x, y=y, width=w, height=h)

        def commit(event=None):
            try:
                new_val = float(entry.get())
            except Exception:
                new_val = old
            problem_label = self.tree.set(row_id, 'ProblemLabel')
            student_name = col_name
            self.controller.apply_edit(problem_label, student_name, float(new_val))
            self.tree.set(row_id, col_name, str(new_val))
            entry.destroy()

        entry.bind('<Return>', commit)
        entry.bind('<FocusOut>', commit)
