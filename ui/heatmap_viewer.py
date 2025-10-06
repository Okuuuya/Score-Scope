import customtkinter as ctk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from models.plot_data_service import PlotDataService
from matplotlib.colors import TwoSlopeNorm, LinearSegmentedColormap


class HeatmapViewer(ctk.CTkToplevel):
    def __init__(self, master, full_df):
        super().__init__(master)
        self.title("Heatmap (Z-score per problem)")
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
        self.full_df = full_df
        self.student_var = ctk.StringVar(value='All')
        self.figure = None
        self.canvas = None
        self._build_ui()
        self._populate_students()
        self._draw()

    def _build_ui(self):
        self.geometry("1100x700")
        top = ctk.CTkFrame(self)
        top.pack(fill='x', padx=8, pady=8)
        ctk.CTkLabel(top, text="Student").pack(side='left')
        self.selector = ctk.CTkOptionMenu(top, values=['All'], variable=self.student_var, corner_radius=0, command=lambda _: self._draw())
        self.selector.pack(side='left', padx=8)
        fig = plt.Figure(figsize=(9, 5.5))
        self.figure = fig
        self.canvas = FigureCanvasTkAgg(fig, master=self)
        self.canvas.get_tk_widget().pack(fill='both', expand=True)

    def _populate_students(self):
        if self.full_df is None or self.full_df.empty:
            return
        names = sorted(self.full_df['Name'].astype(str).unique().tolist())
        self.selector.configure(values=['All'] + names)
        self.student_var.set('All')

    def _draw(self):
        self.figure.clf()
        ax = self.figure.add_subplot(111)
        try:
            payload = PlotDataService.prepare_heatmap_zscore(self.full_df, self.student_var.get())
        except Exception as e:
            ax.text(0.5, 0.5, str(e), ha='center', va='center')
            ax.axis('off')
            self.canvas.draw(); return
        mat = payload['matrix']
        rows = payload['row_labels']
        cols = payload['col_labels']
        # Custom diverging colormap: low=navy, mid=white, high=firebrick3(#CD2626)
        cmap = LinearSegmentedColormap.from_list('navy_firebrick3', ['navy', '#f2f2f2', '#CD2626'])
        vmin = payload['vmin']
        vmax = payload['vmax']
        # Display heatmap with square cells, no edges; ensure white at z=0 via centered norm
        norm = TwoSlopeNorm(vmin=vmin, vcenter=0.0, vmax=vmax)
        im = ax.imshow(mat, aspect='equal', cmap=cmap, norm=norm, interpolation='nearest')
        ax.set_xticks(range(len(cols)))
        ax.set_yticks(range(len(rows)))
        ax.set_xticklabels(cols, rotation=90)
        ax.set_yticklabels(rows)
        # Add colorbar for z-score reference
        cbar = self.figure.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
        cbar.set_label('Z-score')
        for sp in ['top', 'right']:
            ax.spines[sp].set_visible(False)
        self.figure.subplots_adjust(bottom=0.35, right=0.95, left=0.12, top=0.92)
        self.canvas.draw()
