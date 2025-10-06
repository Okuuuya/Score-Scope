import os
from typing import Optional

import matplotlib.pyplot as plt
import matplotlib as mpl
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.colors import TwoSlopeNorm
import pandas as pd

from models.grade_dataset import GradeDataset
from models.plot_data_service import PlotDataService
from models.comment_store import CommentStore
from models.answer_sheet_store import AnswerSheetStore


class SummaryPdfController:
    """Generate a one-page summary PDF for a selected student.

    The PDF includes:
      - Stacked bar chart (Perfect vs Student) using current stack/value mode
      - Per-problem bar chart for the student
      - Z-score heatmap for the student only (white at 0)
      - Table of per-problem scores
      - Comment from Comment Maker
    Saved to the Project Directory as '<Name>_Summary.pdf'.
    """

    def __init__(
        self,
        dataset: GradeDataset,
        comment_store: CommentStore,
        answer_store: AnswerSheetStore,
    ) -> None:
        self.dataset = dataset
        self.comment_store = comment_store
        self.answer_store = answer_store

    def _ensure_project_dir(self) -> str:
        proj = self.answer_store.get_project_dir()
        if not proj:
            raise ValueError("Project directory is not set. Please set it via 'Project Directry'.")
        os.makedirs(proj, exist_ok=True)
        return proj

    @staticmethod
    def _safe_filename(name: str) -> str:
        # Windows forbidden chars: \ / : * ? " < > |
        return "".join(c if c not in '\\/:*?"<>|' else '_' for c in str(name)).strip() or 'student'

    def _get_student_df_and_name(self, student_id) -> tuple[pd.DataFrame, str]:
        if self.dataset.df is None or self.dataset.df.empty:
            raise ValueError("No data loaded.")
        stu_df = self.dataset.scores_for_student(student_id)
        if stu_df.empty:
            raise ValueError("No rows for selected student.")
        try:
            name = str(stu_df.iloc[0]['Name'])
        except Exception:
            name = str(student_id)
        return stu_df, name

    # Exposed helpers for UI
    def list_students(self) -> list[tuple[str, str]]:
        """Return list of (StudentID, Name) tuples sorted by Name."""
        if self.dataset.df is None or self.dataset.df.empty:
            return []
        df = self.dataset.df[['StudentID','Name']].drop_duplicates()
        df = df.sort_values('Name')
        return [(str(r['StudentID']), str(r['Name'])) for _, r in df.iterrows()]

    def find_student_id_by_name(self, name: str) -> Optional[str]:
        if self.dataset.df is None or self.dataset.df.empty:
            return None
        df = self.dataset.df[self.dataset.df['Name'].astype(str) == str(name)]
        if df.empty:
            return None
        return str(df['StudentID'].astype(str).iloc[0])

    def save_summary_pdf(
        self,
        student_id,
        *,
        stack_by: str = 'difficulty',
        value_mode: str = 'total',
        color_by: str = 'difficulty',
    ) -> str:
        proj = self._ensure_project_dir()
        stu_df, name = self._get_student_df_and_name(student_id)
        full_df = self.dataset.df
        # Prepare payloads
        stacked = PlotDataService.prepare_stacked(full_df, stu_df, stack_by, value_mode)
        perprob = PlotDataService.prepare_per_problem(stu_df, color_by)
    # Heatmap will be generated using ALL students, labeling only the target student's name on Y-axis

        safe = self._safe_filename(name)
        out_path = os.path.join(proj, f"{safe}_Summary.pdf")
        # Use a Japanese-capable font to avoid mojibake in comments
        rc = {
            'font.family': 'Meiryo',
            'font.sans-serif': ['Meiryo', 'Yu Gothic', 'MS Gothic', 'Noto Sans CJK JP', 'Segoe UI'],
            'pdf.fonttype': 42,  # embed TrueType fonts
            'text.usetex': False,
            'axes.unicode_minus': False,
        }
        with mpl.rc_context(rc):
            with PdfPages(out_path) as pdf:
                # Pages: Stacked bars for each dimension
                for dim in ['difficulty', 'problem_type', 'field']:
                    try:
                        st = PlotDataService.prepare_stacked(full_df, stu_df, dim, value_mode)
                        fig1 = plt.figure(figsize=(11.7, 8.3), dpi=150)
                        fig1.suptitle(f"Stacked Distribution ({dim}): {name}")
                        ax1 = fig1.add_subplot(111)
                        categories = st['categories']
                        left_vals = st['left_vals']
                        right_vals = st['right_vals']
                        y_label = st['y_label']
                        stack_col = st['stack_col']
                        cmap = plt.get_cmap('tab20')
                        color_map = {cat: cmap(i % 20) for i, cat in enumerate(categories)}
                        x_positions = [0, 1]
                        width = 0.5
                        for x, values, label in zip(x_positions, [left_vals, right_vals], ['Perfect (Max)', name]):
                            bottoms = 0.0
                            for cat in categories:
                                v = float(values.loc[cat]) if cat in values.index else 0.0
                                ax1.bar([x], [v], bottom=[bottoms], color=color_map[cat], edgecolor='black', linewidth=0.3, width=width)
                                bottoms += v
                        ax1.set_xticks(x_positions); ax1.set_xticklabels(['Perfect (Max)', name])
                        ax1.set_ylabel(y_label)
                        if y_label == 'Percentage': ax1.set_ylim(0, 100)
                        for sp in ['top','right']: ax1.spines[sp].set_visible(False)
                        import matplotlib.patches as mpatches
                        handles = [mpatches.Patch(color=color_map[c], label=str(c)) for c in categories]
                        ax1.legend(handles=handles, title=stack_col, frameon=False, loc='upper left', bbox_to_anchor=(1.02, 1.0))
                        fig1.tight_layout(rect=[0.03, 0.03, 0.85, 0.95])
                        pdf.savefig(fig1); plt.close(fig1)
                    except Exception as e:
                        fig_err = plt.figure(figsize=(11.7, 8.3), dpi=150)
                        fig_err.text(0.5, 0.5, f"Failed to render stacked page ({dim}):\n{e}", ha='center', va='center')
                        pdf.savefig(fig_err); plt.close(fig_err)

                # Page: Per-problem bars
                try:
                    fig2 = plt.figure(figsize=(11.7, 8.3), dpi=150)
                    fig2.suptitle(f"Scores per Problem: {name}")
                    ax2 = fig2.add_subplot(111)
                    labels = perprob['labels']
                    scores = perprob['scores']
                    max_scores = perprob['max_scores']
                    ax2.bar(labels, scores, color='#4a90e2', edgecolor='black', linewidth=0.3)
                    ax2.set_ylabel('Score')
                    try:
                        ylim_top = max(float(max_scores.max()), float(scores.max())) * 1.1
                    except Exception:
                        ylim_top = float(scores.max()) * 1.1
                    ax2.set_ylim(0, ylim_top)
                    ax2.tick_params(axis='x', labelrotation=90)
                    for sp in ['top','right']: ax2.spines[sp].set_visible(False)
                    fig2.tight_layout(rect=[0.05, 0.05, 0.97, 0.95])
                    pdf.savefig(fig2); plt.close(fig2)
                except Exception as e:
                    fig_err = plt.figure(figsize=(11.7, 8.3), dpi=150)
                    fig_err.text(0.5, 0.5, f"Failed to render per-problem page:\n{e}", ha='center', va='center')
                    pdf.savefig(fig_err); plt.close(fig_err)

                # Page: Heatmap (All rows, only target student's name labeled)
                try:
                    fig3 = plt.figure(figsize=(11.7, 8.3), dpi=150)
                    fig3.suptitle(f"Z-score Heatmap: {name}")
                    ax3 = fig3.add_subplot(111)
                    # Build ALL-students heatmap but label only the selected student's row on Y-axis
                    heat_all = PlotDataService.prepare_heatmap_zscore(full_df, only_student=None)
                    mat = heat_all['matrix']
                    cols = heat_all['col_labels']
                    rows = heat_all['row_labels']
                    cmap_hm = heat_all['cmap']
                    vmin = heat_all['vmin']; vmax = heat_all['vmax']
                    norm = TwoSlopeNorm(vmin=vmin, vcenter=0.0, vmax=vmax)
                    im = ax3.imshow(mat, aspect='auto', cmap=cmap_hm, norm=norm, interpolation='nearest')
                    # Y ticks: only the target student's name, others blank
                    nrows = mat.shape[0]
                    ax3.set_yticks(range(nrows))
                    try:
                        idx = rows.index(name)
                    except ValueError:
                        idx = None
                    ylabels = [''] * nrows
                    if idx is not None:
                        ylabels[idx] = name
                    ax3.set_yticklabels(ylabels)
                    ax3.set_xticks(range(len(cols))); ax3.set_xticklabels(cols, rotation=90)
                    for sp in ['top','right']: ax3.spines[sp].set_visible(False)
                    cbar = fig3.colorbar(im, ax=ax3, fraction=0.035, pad=0.02)
                    cbar.set_label('Z-score')
                    fig3.tight_layout(rect=[0.05, 0.05, 0.97, 0.95])
                    pdf.savefig(fig3); plt.close(fig3)
                except Exception as e:
                    fig_err = plt.figure(figsize=(11.7, 8.3), dpi=150)
                    fig_err.text(0.5, 0.5, f"Failed to render heatmap page:\n{e}", ha='center', va='center')
                    pdf.savefig(fig_err); plt.close(fig_err)

                # Page: Table (per-problem)
                try:
                    fig4 = plt.figure(figsize=(11.7, 8.3), dpi=150)
                    fig4.suptitle(f"Per-Problem Scores: {name}")
                    ax4 = fig4.add_subplot(111)
                    ax4.axis('off')
                    labels_list = perprob['labels'].astype(str).tolist()
                    # Compute per-problem average across all students
                    tmp = full_df.copy()
                    if 'ProblemLabel' not in tmp.columns and 'question_number' in tmp.columns:
                        tmp['ProblemLabel'] = tmp['question_number']
                    avg_series = tmp.groupby('ProblemLabel')['Score'].mean()
                    # Align by string labels
                    try:
                        avg_series.index = avg_series.index.astype(str)
                    except Exception:
                        pass
                    avg_values = [float(avg_series.get(lbl, 0.0)) for lbl in labels_list]
                    tbl = pd.DataFrame({
                        'Problem': labels_list,
                        'Score': [float(x) for x in perprob['scores'].tolist()],
                        'Max': [float(x) for x in perprob['max_scores'].tolist()],
                        'Average': avg_values,
                    })
                    tbl['%'] = (tbl['Score'] / tbl['Max'] * 100.0).round(1).fillna(0.0)
                    table = ax4.table(cellText=tbl.values, colLabels=list(tbl.columns), loc='upper left', cellLoc='center')
                    table.auto_set_font_size(False); table.set_fontsize(9); table.scale(1, 1.2)
                    fig4.tight_layout(rect=[0.03, 0.03, 0.97, 0.95])
                    pdf.savefig(fig4); plt.close(fig4)
                except Exception as e:
                    fig_err = plt.figure(figsize=(11.7, 8.3), dpi=150)
                    fig_err.text(0.5, 0.5, f"Failed to render table page:\n{e}", ha='center', va='center')
                    pdf.savefig(fig_err); plt.close(fig_err)

                # Page: Comment
                try:
                    fig5 = plt.figure(figsize=(11.7, 8.3), dpi=150)
                    fig5.suptitle(f"Comment: {name}")
                    ax5 = fig5.add_subplot(111)
                    ax5.axis('off')
                    comment = self.comment_store.get(name)
                    disp = comment if comment else '(No comment)'
                    fig5.text(0.05, 0.9, 'Comment', fontsize=14, weight='bold', ha='left', va='top')
                    fig5.text(0.05, 0.82, disp, fontsize=12, ha='left', va='top', wrap=True)
                    fig5.tight_layout(rect=[0.03, 0.03, 0.97, 0.95])
                    pdf.savefig(fig5); plt.close(fig5)
                except Exception as e:
                    fig_err = plt.figure(figsize=(11.7, 8.3), dpi=150)
                    fig_err.text(0.5, 0.5, f"Failed to render comment page:\n{e}", ha='center', va='center')
                    pdf.savefig(fig_err); plt.close(fig_err)

        return out_path
