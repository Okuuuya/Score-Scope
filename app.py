import sys
import os

import customtkinter as ctk

from models.grade_dataset import GradeDataset
from controllers.file_controller import FileController
from controllers.plot_controller import PlotController
from ui.main_window import MainWindow


ctk.set_appearance_mode("light")  # Modes: "System" (standard), "Dark", "Light"
ctk.set_default_color_theme("blue")

def main():
    root = ctk.CTk()
    root.title("Score Scope")
    # Set app icon for all windows (default), using score-scope.ico
    def _resource_path(relative: str) -> str:
        """Return absolute path to resource for dev, PyInstaller onefile/onedir.

        - onefile: use sys._MEIPASS
        - onedir: use directory of sys.executable
        - dev: use directory of this file
        """
        try:
            if getattr(sys, 'frozen', False):
                # Running in a bundle (PyInstaller)
                base_path = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
            else:
                base_path = os.path.abspath(os.path.dirname(__file__))
        except Exception:
            base_path = os.path.abspath(os.path.dirname(__file__))
        return os.path.join(base_path, relative)

    try:
        icon_candidates = [
            _resource_path('score-scope.ico'),
            # Fallback: absolute path provided by the user in this repo (development machine)
            r"../score-scope.ico",
        ]
        for _icon in icon_candidates:
            if _icon and os.path.exists(_icon):
                # default= sets for all future toplevel windows
                root.iconbitmap(default=_icon)
                break
    except Exception:
        # Ignore icon errors; app still functions without custom icon
        pass
    dataset = GradeDataset()
    main_window = None
    def on_file_loaded(path):
        main_window.on_file_loaded(path)
    file_controller = FileController(dataset, on_file_loaded)
    plot_controller = PlotController(dataset, None)  # Will set plot_panel after UI init
    main_window = MainWindow(root, dataset, file_controller, plot_controller)
    plot_controller.plot_panel = main_window.plot_panel
    main_window.pack(fill="both", expand=True)
    root.state("zoomed")
    # If a .scproject path is passed as an argument, open it on startup
    try:
        arg_path = next((a for a in sys.argv[1:] if a.lower().endswith(".scproject")), None)
        if arg_path:
            main_window.open_project_file(arg_path)
    except Exception:
        # Fail silently; controller shows dialogs on errors
        pass
    root.mainloop()

if __name__ == "__main__":
    main()
