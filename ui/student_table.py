import customtkinter as ctk
from tkinter import ttk


class StudentTable(ctk.CTkFrame):
    """Displays a sortable table of students with extended aggregates (without Max / Percentage)."""
    def __init__(self, master, dataset, on_select):
        super().__init__(master)
        self.dataset = dataset
        self.on_select = on_select
        self.tree = None
        self.base_columns = ("StudentID", "Name", "Total")
        self._build_table()

    def _build_table(self):
        # Use grid to place tree and scrollbars
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(self, columns=self.base_columns, show="headings")
        for col in self.base_columns:
            self.tree.heading(col, text=col, command=lambda c=col: self._sort_by(c, False))
            self.tree.column(col, anchor="center")

        # Scrollbars
        vbar = ctk.CTkScrollbar(self, orientation="vertical", command=self.tree.yview)
        hbar = ctk.CTkScrollbar(self, orientation="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vbar.set, xscrollcommand=hbar.set)

        # Layout
        self.tree.grid(row=0, column=0, sticky="nsew")
        vbar.grid(row=0, column=1, sticky="ns")
        hbar.grid(row=1, column=0, sticky="ew")
        # bind selection
        self.tree.bind("<ButtonRelease-1>", self._on_row_click)

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            df = self.dataset.aggregated_summary()
        except Exception:
            try:
                df = self.dataset.summary_by_student()
            except Exception:
                return
        # Drop Max / Percentage if present
        for drop_col in ["Max", "Percentage"]:
            if drop_col in df.columns:
                df = df.drop(columns=[drop_col])
        cols = list(df.columns)
        ordered = [c for c in ["StudentID", "Name", "Total"] if c in cols]
        extras = [c for c in cols if c not in ordered]
        final_cols = ordered + extras
        if tuple(final_cols) != self.tree["columns"]:
            # Recreate tree with same scrollbars and layout
            for w in self.grid_slaves():
                w.grid_forget()
            self.tree.destroy()
            self.tree = ttk.Treeview(self, columns=final_cols, show="headings")
            for col in final_cols:
                self.tree.heading(col, text=col, command=lambda c=col: self._sort_by(c, False))
                self.tree.column(col, anchor="center", width=90)
            vbar = ctk.CTkScrollbar(self, orientation="vertical", command=self.tree.yview)
            hbar = ctk.CTkScrollbar(self, orientation="horizontal", command=self.tree.xview)
            self.tree.configure(yscrollcommand=vbar.set, xscrollcommand=hbar.set)
            self.grid_rowconfigure(0, weight=1)
            self.grid_columnconfigure(0, weight=1)
            self.tree.grid(row=0, column=0, sticky="nsew")
            vbar.grid(row=0, column=1, sticky="ns")
            hbar.grid(row=1, column=0, sticky="ew")
            self.tree.bind("<ButtonRelease-1>", self._on_row_click)
        for _, row in df.iterrows():
            values = [row[col] for col in final_cols]
            self.tree.insert("", "end", values=values)

    def _on_row_click(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            student_id = self.tree.item(item, "values")[0]
            self.on_select(student_id)

    def _sort_by(self, col, descending):
        data = [(self.tree.set(child, col), child) for child in self.tree.get_children("")]
        def try_float(v):
            try:
                return float(str(v).replace('%',''))
            except Exception:
                return v
        data.sort(key=lambda t: try_float(t[0]), reverse=descending)
        for idx, (_, child) in enumerate(data):
            self.tree.move(child, '', idx)
        self.tree.heading(col, command=lambda: self._sort_by(col, not descending))
