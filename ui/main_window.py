import customtkinter as ctk

from ui.student_table import StudentTable
from ui.plot_panel import PlotPanel
from ui.row_data_viewer import RowDataViewer
from ui.comment_maker import CommentMaker
from ui.answer_sheet_saver import AnswerSheetSaver
from ui.answer_sheet_viewer import AnswerSheetViewer
from ui.summary_pdf_saver import SummaryPdfSaver
from controllers.row_data_controller import RowDataController
from controllers.comment_controller import CommentController
from controllers.answer_sheet_controller import AnswerSheetController
from controllers.summary_pdf_controller import SummaryPdfController
from controllers.project_controller import ProjectController
from models.answer_sheet_store import AnswerSheetStore
from models.comment_store import CommentStore


class MainWindow(ctk.CTkFrame):
    """Main window layout: menu, splitter, status bar."""
    def __init__(self, master, dataset, file_controller, plot_controller):
        super().__init__(master)
        self.dataset = dataset
        self.file_controller = file_controller
        self.plot_controller = plot_controller
        self.file_path = None
        self.selected_student = None
        # comment store init
        self._comment_store = CommentStore()
        # answer sheet store/controller init
        self._answer_store = AnswerSheetStore()
        self._answer_ctrl = AnswerSheetController(self.dataset, self._answer_store)
        # summary pdf controller
        self._summary_ctrl = SummaryPdfController(self.dataset, self._comment_store, self._answer_store)
        # project controller
        self._project_ctrl = ProjectController(self.dataset, self._comment_store, self._answer_store, self._on_any_loaded)
        # build UI after controllers are ready
        self._build_ui()

    def _build_ui(self):
        self.pack(fill="both", expand=True)
        # Menu
        menubar = ctk.CTkFrame(self)
        menubar.pack(fill="x")
        # Small UI font for buttons
        small_font = ctk.CTkFont(size=12)
        # Save Summary PDF button (far left)
        save_summary_btn = ctk.CTkButton(
            menubar, text="Save Summary PDF", corner_radius=0,
            command=self.on_save_summary_pdf, width=100, height=28, font=small_font
        )
        proj_btn = ctk.CTkButton(
            menubar, text="Project Directory", corner_radius=0,
            command=self.open_project_directory_dialog, width=120, height=28, font=small_font
        )
        import_btn = ctk.CTkButton(
            menubar, text="Import CSV", command=self.file_controller.import_csv,
            corner_radius=0, width=120, height=28, font=small_font
        )
        row_view_btn = ctk.CTkButton(
            menubar, text="Row Data Viewer", corner_radius=0,
            command=self.open_row_data_viewer, width=120, height=28, font=small_font
        )
        comment_btn = ctk.CTkButton(
            menubar, text="Comment Maker", corner_radius=0,
            command=self.open_comment_maker, width=120, height=28, font=small_font
        )
        saver_btn = ctk.CTkButton(
            menubar, text="Answer Sheet Saver", corner_radius=0,
            command=self.open_answer_sheet_saver, width=120, height=28, font=small_font
        )
        viewer_btn = ctk.CTkButton(
            menubar, text="Answer Sheet Viewer", corner_radius=0,
            command=self.open_answer_sheet_viewer, width=120, height=28, font=small_font
        )
        save_summary_btn.pack(side="left", padx=4, pady=3)
        proj_btn.pack(side="left", padx=4, pady=3)
        # Project Save/Open
        ctk.CTkButton(
            menubar, text="Save Project", corner_radius=0,
            command=self._project_ctrl.save_project, width=120, height=28, font=small_font
        ).pack(side="left", padx=4, pady=3)
        ctk.CTkButton(
            menubar, text="Open Project", corner_radius=0,
            command=self._project_ctrl.open_project, width=120, height=28, font=small_font
        ).pack(side="left", padx=4, pady=3)
        import_btn.pack(side="left", padx=4, pady=3)
        row_view_btn.pack(side="left", padx=4, pady=3)
        comment_btn.pack(side="left", padx=4, pady=3)
        saver_btn.pack(side="left", padx=4, pady=3)
        viewer_btn.pack(side="left", padx=4, pady=3)

        # Splitter area: enforce 1:1 horizontal ratio between table and figure
        splitter = ctk.CTkFrame(self)
        splitter.pack(fill="both", expand=True)
        splitter.grid_rowconfigure(0, weight=1)
        splitter.grid_columnconfigure(0, weight=1, uniform="split")
        splitter.grid_columnconfigure(1, weight=1, uniform="split")

        self.student_table = StudentTable(splitter, self.dataset, self.on_student_selected)
        self.student_table.grid(row=0, column=0, sticky="nsew", padx=6, pady=8)

        self.plot_panel = PlotPanel(splitter)
        self.plot_panel.grid(row=0, column=1, sticky="nsew", padx=6, pady=8)

        # Status bar
        self.status = ctk.CTkLabel(self, text="No file loaded.")
        self.status.pack(fill="x", side="bottom")

    def open_project_file(self, path: str):
        """Open a project file (.scproject) directly via the project controller.

        This is intended for startup-argument or file-association based opening.
        """
        try:
            self._project_ctrl.open_project_path(path)
        except Exception:
            # The controller already shows a messagebox on error.
            pass

    def on_save_summary_pdf(self):
        # Open selection window to choose a student and save
        SummaryPdfSaver(self, self._summary_ctrl, self.plot_panel, self.dataset)

    def _refresh_after_edit(self):
        # Refresh table and plot after row data edit
        self.student_table.refresh()
        # Update plot panel full dataset as underlying df changed
        try:
            self.plot_panel.set_full_dataset(self.dataset.df)
        except Exception:
            pass
        if self.selected_student is not None:
            self.plot_controller.refresh_for_student(self.selected_student)
        if self.file_path:
            self.status.configure(text=f"Saved & Reloaded: {self.file_path}")

    def open_row_data_viewer(self):
        if self.dataset.df is None or self.dataset.df.empty:
            # No data yet; prompt to import
            top = ctk.CTkToplevel(self)
            top.title("Info")
            # apply icon
            try:
                from utils.window_icon import apply_app_icon
                apply_app_icon(top)
            except Exception:
                pass
            ctk.CTkLabel(top, text="Please import a CSV first.").pack(padx=16, pady=16)
            ctk.CTkButton(top, text="OK", command=top.destroy, corner_radius=0).pack(pady=8)
            return
        controller = RowDataController(self.dataset, self._refresh_after_edit)
        RowDataViewer(self, self.dataset, controller)

    def open_comment_maker(self):
        ctrl = CommentController(self.dataset, self._comment_store)
        CommentMaker(self, ctrl)

    def open_project_directory_dialog(self):
        self._answer_ctrl.choose_project_directory()

    def open_answer_sheet_saver(self):
        AnswerSheetSaver(self, self._answer_ctrl)

    def open_answer_sheet_viewer(self):
        AnswerSheetViewer(self, self._answer_ctrl)

    def on_file_loaded(self, file_path):
        self.file_path = file_path
        self.selected_student = None
        self.student_table.refresh()
        # Provide full dataset to plot panel for features like Heatmap
        try:
            self.plot_panel.set_full_dataset(self.dataset.df)
        except Exception:
            pass
        self.plot_panel.clear()
        self.status.configure(text=f"Loaded: {file_path}")

    def _on_any_loaded(self, label: str = ""):
        # Common refresh routine when CSV or Project load changes data
        try:
            self.student_table.refresh()
        except Exception:
            pass
        try:
            self.plot_panel.set_full_dataset(self.dataset.df)
        except Exception:
            pass
        if label:
            self.status.configure(text=f"Loaded: {label}")

    def on_student_selected(self, student_id):
        self.selected_student = student_id
        self.plot_controller.on_student_selected(student_id)
        try:
            summary_df = self.dataset.aggregated_summary().set_index("StudentID")
        except Exception:
            summary_df = self.dataset.summary_by_student().set_index("StudentID")
        try:
            key = int(student_id) if student_id in summary_df.index.astype(str) else student_id
            name = summary_df.loc[key, "Name"]
        except Exception:
            name = str(student_id)
        self.status.configure(text=f"Loaded: {self.file_path} | Student: {name} ({student_id})")
