import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

from utils.tooltip import Tooltip
from models.plot_data_service import PlotDataService

# Use Windows default font
plt.rcParams['font.family'] = 'Segoe UI'

class PlotPanel(ctk.CTkFrame):
    """Charts panel with per-problem bars and class-based stacked bars.

    Modes:
      - problems: per-problem bar chart (color by attribute)
      - class_stacked: stacked bars by Class with selectable stack dimension
        (difficulty/problem_type/field), left=ideal(Max) distribution, right=selected student's class distribution.
    """
    def __init__(self, master):
        super().__init__(master)
        self.canvas = None
        self.figure = None
        self.tooltip = None
        # Controls state
        self.mode = 'problems'
        self.color_by = 'difficulty'
        self.stack_by = 'difficulty'
        self.value_mode = 'total'  # 'total' or 'percent'
        self.last_student_df = None
        self.full_df = None  # set via set_full_dataset
        self._mpl_cids: list[int] = []
        # Appearance settings
        self.stack_bar_width = 0.35  # thinner stacked bars
        self._build_ui()

    def _build_ui(self):
        top = ctk.CTkFrame(self)
        top.pack(fill='x')
        # Small font and compact controls
        small_font = ctk.CTkFont(size=12)
        # Squared controls
        self.mode_option = ctk.CTkOptionMenu(
            top,
            values=['problems', 'class_stacked'],
            command=self._on_mode_change,
            corner_radius=0,
            font=small_font,
            width=100,
            height=28,
        )
        self.mode_option.set(self.mode)
        self.mode_option.pack(side='left', padx=4, pady=4)

        self.color_option = ctk.CTkOptionMenu(
            top,
            values=['difficulty', 'problem_type', 'field'],
            command=self._on_color_change,
            corner_radius=0,
            font=small_font,
            width=100,
            height=28,
        )
        self.color_option.set(self.color_by)
        self.color_option.pack(side='left', padx=4, pady=4)

        self.stack_option = ctk.CTkOptionMenu(
            top,
            values=['difficulty', 'problem_type', 'field'],
            command=self._on_stack_change,
            corner_radius=0,
            font=small_font,
            width=100,
            height=28,
        )
        self.stack_option.set(self.stack_by)
        self.stack_option.pack(side='left', padx=4, pady=4)

        self.value_option = ctk.CTkOptionMenu(
            top,
            values=['total', 'percent(100=Max)'],
            command=self._on_value_change,
            corner_radius=0,
            font=small_font,
            width=100,
            height=28,
        )
        self.value_option.set('total')
        self.value_option.pack(side='left', padx=4, pady=4)

        # Show Heatmap button
        def open_heatmap():
            from ui.heatmap_viewer import HeatmapViewer
            if self.full_df is None or len(getattr(self.full_df, 'columns', [])) == 0:
                dlg = ctk.CTkToplevel(self)
                dlg.title('Info'); ctk.CTkLabel(dlg, text='Please import data first.').pack(padx=16, pady=16)
                try:
                    from utils.window_icon import apply_app_icon
                    apply_app_icon(dlg)
                except Exception:
                    pass
                ctk.CTkButton(dlg, text='OK', command=dlg.destroy, corner_radius=0).pack(pady=8)
                return
            HeatmapViewer(self, self.full_df)
        heatmap_btn = ctk.CTkButton(top, text='Show Heatmap', corner_radius=0, command=open_heatmap, width=130, height=28, font=small_font)
        heatmap_btn.pack(side='right', padx=4, pady=4)

        # Figure
        self.figure = plt.Figure(figsize=(7.5, 4.0))
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().pack(fill='both', expand=True)
        self.tooltip = Tooltip(self.canvas.get_tk_widget())
        self.ax = None

        # Show/hide controls based on mode
        self._sync_controls_visibility()

    # Public API
    def set_full_dataset(self, df):
        self.full_df = df

    # Control handlers
    def _on_mode_change(self, value):
        self.mode = value
        self._sync_controls_visibility()
        if self.last_student_df is not None:
            if self.mode == 'problems':
                self.draw_bar(self.last_student_df)
            else:
                self.draw_class_stacked(self.last_student_df)

    def _on_color_change(self, value):
        self.color_by = value
        if self.mode == 'problems' and self.last_student_df is not None:
            self.draw_bar(self.last_student_df)

    def _on_stack_change(self, value):
        self.stack_by = value
        if self.mode == 'class_stacked' and self.last_student_df is not None:
            self.draw_class_stacked(self.last_student_df)

    def _on_value_change(self, value):
        self.value_mode = 'percent' if value.startswith('percent') else 'total'
        if self.mode == 'class_stacked' and self.last_student_df is not None:
            self.draw_class_stacked(self.last_student_df)

    def _sync_controls_visibility(self):
        # color_by is only for per-problem chart
        if self.mode == 'problems':
            self.color_option.configure(state='normal')
            self.stack_option.configure(state='disabled')
            self.value_option.configure(state='disabled')
        else:
            self.color_option.configure(state='disabled')
            self.stack_option.configure(state='normal')
            self.value_option.configure(state='normal')

    # Utility
    def _disconnect_events(self):
        for cid in self._mpl_cids:
            self.figure.canvas.mpl_disconnect(cid)
        self._mpl_cids.clear()

    def clear(self):
        self._disconnect_events()
        self.tooltip.hide()
        self.figure.clf()
        self.ax = None
        self.figure.canvas.draw()

    def _assign_colors(self, categories):
        unique = list(dict.fromkeys(categories))
        cmap = plt.get_cmap('tab20')
        mapping = {cat: cmap(i % 20) for i, cat in enumerate(unique)}
        return [mapping[c] for c in categories], mapping

    # Per-problem bar chart
    def draw_bar(self, student_df):
        self.last_student_df = student_df
        if self.mode != 'problems':
            self.draw_class_stacked(student_df)
            return
        self.clear()
        if student_df.empty:
            return
        if self.ax is None:
            self.ax = self.figure.add_subplot(111)
        # Prepare data via service
        try:
            payload = PlotDataService.prepare_per_problem(student_df, self.color_by)
        except Exception as e:
            ax = self.figure.add_subplot(111)
            ax.text(0.5, 0.5, str(e), ha='center', va='center')
            ax.axis('off'); self.figure.canvas.draw(); return
        labels = payload['labels']
        scores = payload['scores']
        max_scores = payload['max_scores']
        color_attr = payload['color_attr']
        cats = payload['categories_series']
        if color_attr:
            colors, cmap_dict = self._assign_colors(cats)
        else:
            colors = ['#4a90e2'] * len(scores)
            cmap_dict = {}
        bars = self.ax.bar(labels, scores, color=colors, edgecolor='black', linewidth=0.3)
        self.ax.set_ylabel('Score')
        title_name = student_df.iloc[0].get('Name', '') if 'Name' in student_df.columns else ''
        self.ax.set_title(f'Scores for {title_name}')
        try:
            ylim_top = max(float(max_scores.max()), float(scores.max())) * 1.1
        except Exception:
            ylim_top = float(scores.max()) * 1.1
        self.ax.set_ylim(0, ylim_top)
        self.ax.tick_params(axis='x', labelrotation=90)
        for spine in ['top', 'right']:
            self.ax.spines[spine].set_visible(False)
        if color_attr and len(set(cats)) > 1:
            import matplotlib.patches as mpatches
            handles = [mpatches.Patch(color=col, label=cat) for cat, col in cmap_dict.items()]
            self.ax.legend(handles=handles, title=color_attr, frameon=False, loc='upper left', bbox_to_anchor=(1.01, 1))
            # Narrow plot width to leave more room for legend
            self.figure.subplots_adjust(right=0.72, bottom=0.32)
        else:
            self.figure.subplots_adjust(bottom=0.32, right=0.96)
        self.figure.canvas.draw()
        def on_motion(event):
            if event.inaxes != self.ax:
                self.tooltip.hide(); return
            for bar, sc, mx in zip(bars, scores, max_scores):
                if bar.contains(event)[0]:
                    pct = (sc/mx*100) if (mx and mx!=0) else 0
                    extra = ''
                    if cats is not None:
                        idx = list(bars).index(bar)
                        extra = f"\n{color_attr or self.color_by}: {cats.iloc[idx]}"
                    self.tooltip.show(f"{sc} / {mx} ({pct:.1f}%)"+extra, event.x, event.y)
                    return
            self.tooltip.hide()
        self._mpl_cids.append(self.figure.canvas.mpl_connect('motion_notify_event', on_motion))
        self._mpl_cids.append(self.figure.canvas.mpl_connect('figure_leave_event', lambda e: self.tooltip.hide()))

    # Class-based stacked bars (reworked: no Class required, stack by selected category)
    def draw_class_stacked(self, student_df):
        self.last_student_df = student_df
        self.clear()
        source_df = self.full_df if self.full_df is not None else student_df
        # Prepare stacked payload via service
        try:
            payload = PlotDataService.prepare_stacked(source_df, student_df, self.stack_by, self.value_option.get())
        except Exception as e:
            ax = self.figure.add_subplot(111)
            ax.text(0.5, 0.5, str(e), ha='center', va='center')
            ax.axis('off'); self.figure.canvas.draw(); return
        categories = payload['categories']
        left_vals = payload['left_vals']
        right_vals = payload['right_vals']
        y_label = payload['y_label']
        stack_col = payload['stack_col']
        # Plot two stacked bars: narrow right to leave legend room
        gs = self.figure.add_gridspec(1, 2, wspace=0.30, left=0.08, right=0.76, top=0.90, bottom=0.30)
        ax_left = self.figure.add_subplot(gs[0, 0])
        ax_right = self.figure.add_subplot(gs[0, 1])
        cmap = plt.get_cmap('tab20')
        color_map = {cat: cmap(i % 20) for i, cat in enumerate(categories)}
        # Helper to draw single stacked bar
        def draw_single_stacked(ax, values, title):
            bottoms = 0.0
            bars = []
            for cat in categories:
                v = float(values.loc[cat]) if cat in values.index else 0.0
                b = ax.bar([0], [v], bottom=[bottoms], color=color_map[cat], edgecolor='black', linewidth=0.3, width=self.stack_bar_width)
                bars.append((cat, b))
                bottoms += v
            ax.set_xticks([0])
            ax.set_xticklabels([title], rotation=0)
            ax.set_ylabel(y_label)
            if y_label == 'Percentage':
                ax.set_ylim(0, 100)
            for sp in ['top','right']:
                ax.spines[sp].set_visible(False)
            return bars
        bars_left = draw_single_stacked(ax_left, left_vals, 'Perfect (Max)')
        # Student label
        title_name = ''
        try:
            title_name = student_df.iloc[0].get('Name','')
        except Exception:
            title_name = ''
        bars_right = draw_single_stacked(ax_right, right_vals, f"{title_name or 'Student'}")
        # Legend
        import matplotlib.patches as mpatches
        handles = [mpatches.Patch(color=color_map[c], label=str(c)) for c in categories]
        ax_right.legend(handles=handles, title=stack_col, frameon=False, loc='upper left', bbox_to_anchor=(1.02, 1.0))
        self.figure.canvas.draw()
        # Hover tooltips
        def on_motion(event):
            if event.inaxes not in (ax_left, ax_right):
                self.tooltip.hide(); return
            target = bars_left if event.inaxes is ax_left else bars_right
            chart = 'Perfect' if event.inaxes is ax_left else 'Student'
            for cat, cont in target:
                for rect in cont:
                    if rect.contains(event)[0]:
                        val = rect.get_height()
                        self.tooltip.show(f"{chart}\n{stack_col}: {cat}\n{y_label}: {val:.1f}", event.x, event.y)
                        return
            self.tooltip.hide()
        self._mpl_cids.append(self.figure.canvas.mpl_connect('motion_notify_event', on_motion))
        self._mpl_cids.append(self.figure.canvas.mpl_connect('figure_leave_event', lambda e: self.tooltip.hide()))
