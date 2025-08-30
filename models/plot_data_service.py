

import pandas as pd
from typing import Optional, Dict, Any
import numpy as np
from matplotlib.colors import LinearSegmentedColormap


class PlotDataService:
    """Prepares data payloads for PlotPanel to render charts.

    Moves pandas-heavy logic out of the UI layer for maintainability.
    """

    @staticmethod
    def _ensure_maxscore(df: pd.DataFrame) -> pd.DataFrame:
        if 'MaxScore' not in df.columns and 'point' in df.columns:
            df = df.copy()
            df['MaxScore'] = df['point']
        return df

    @staticmethod
    def _resolve_col(df: pd.DataFrame, name: str) -> Optional[str]:
        if name in df.columns:
            return name
        alt = name.replace('_', ' ')
        if alt in df.columns:
            return alt
        return None

    @staticmethod
    def prepare_per_problem(student_df: pd.DataFrame, color_by: str) -> Dict[str, Any]:
        if student_df is None or student_df.empty:
            raise ValueError('No student data to plot.')
        df = PlotDataService._ensure_maxscore(student_df)
        # Labels
        if 'ProblemLabel' in df.columns:
            labels = df['ProblemLabel'].astype(str)
        elif 'question_number' in df.columns:
            labels = df['question_number'].astype(str)
        else:
            labels = df.index.astype(str)
        # Scores and Max
        if 'Score' in df.columns:
            scores = df['Score']
        elif 'score' in df.columns:
            scores = df['score']
        else:
            raise ValueError('Score column not found')
        max_scores = df['MaxScore'] if 'MaxScore' in df.columns else scores
        # Color by
        color_attr = PlotDataService._resolve_col(df, color_by)
        cats = df[color_attr].astype(str).fillna('') if color_attr else None
        return {
            'labels': labels,
            'scores': scores,
            'max_scores': max_scores,
            'color_attr': color_attr,
            'categories_series': cats,
        }

    @staticmethod
    def prepare_stacked(full_df: pd.DataFrame, student_df: pd.DataFrame, stack_by: str, value_mode: str) -> Dict[str, Any]:
        if full_df is None or full_df.empty:
            raise ValueError('No data')
        src = PlotDataService._ensure_maxscore(full_df)
        stack_col = PlotDataService._resolve_col(src, stack_by)
        if not stack_col:
            raise ValueError(f'Missing required column: {stack_by}')
        if 'Score' not in src.columns:
            raise ValueError('Score column not found')
        # Categories (based on per-problem metadata if available)
        if 'ProblemLabel' in src.columns:
            per_problem_meta = src.groupby('ProblemLabel').agg(
                MaxScore=('MaxScore', 'max'),
                category=(stack_col, 'first'),
            ).reset_index()
            categories = sorted(per_problem_meta['category'].dropna().astype(str).unique().tolist())
        else:
            per_problem_meta = None
            categories = sorted(src[stack_col].dropna().astype(str).unique().tolist())
        if not categories:
            raise ValueError(f'No categories in {stack_col}')
        # Left (ideal) — sum MaxScore once per problem to avoid multiplying by number of students
        if 'MaxScore' in src.columns:
            if per_problem_meta is not None:
                left_agg = per_problem_meta.groupby('category')['MaxScore'].sum().reindex(categories).fillna(0.0)
            else:
                # Fallback when ProblemLabel missing: best effort on src
                left_agg = src.groupby(stack_col)['MaxScore'].sum().reindex(categories).fillna(0.0)
            left_total = float(left_agg.sum()) if float(left_agg.sum()) != 0.0 else 0.0
        else:
            # Very unlikely given _ensure_maxscore, but keep a fallback
            left_agg = src.groupby(stack_col)['Score'].sum().reindex(categories).fillna(0.0)
            left_total = float(left_agg.sum()) if float(left_agg.sum()) != 0.0 else 0.0
        # Student subset
        if student_df is None or student_df.empty:
            raise ValueError('No student data')
        # Identify student rows in src by StudentID or Name
        if 'StudentID' in student_df.columns:
            sid = student_df['StudentID'].iloc[0]
            stu_df = src[src['StudentID'] == sid]
        elif 'Name' in student_df.columns:
            nm = student_df['Name'].iloc[0]
            stu_df = src[src['Name'] == nm]
        else:
            # assume student_df already filters rows
            stu_df = PlotDataService._ensure_maxscore(student_df)
        right_score = stu_df.groupby(stack_col)['Score'].sum().reindex(categories).fillna(0.0)
        if 'MaxScore' in stu_df.columns:
            right_max = stu_df.groupby(stack_col)['MaxScore'].sum().reindex(categories).fillna(0.0)
            stu_max_total = float(right_max.sum()) if not stu_df.empty else 0.0
        else:
            stu_max_total = float(right_score.sum()) if not stu_df.empty else 0.0
        # Values
        if value_mode.startswith('percent') or value_mode == 'percent':
            left_vals = (left_agg / left_total * 100.0) if left_total else left_agg * 0
            right_vals = (right_score / stu_max_total * 100.0) if stu_max_total else right_score * 0
            y_label = 'Percentage'
        else:
            left_vals = left_agg.astype(float)
            right_vals = right_score.astype(float)
            y_label = 'Total Score'
        return {
            'categories': categories,
            'left_vals': left_vals,
            'right_vals': right_vals,
            'y_label': y_label,
            'stack_col': stack_col,
        }

    # ---- Heatmap (Z-score per problem) ----
    @staticmethod
    def _diverging_cmap_firebrick_white_navy(n_colors: int = 256) -> LinearSegmentedColormap:
        """Create a diverging colormap Firebrick3 -> White -> Navy with exact white at center.

        Using a three-stop segmented colormap guarantees that norm(vcenter=0) maps to pure white.
        """
        firebrick3 = (205/255.0, 38/255.0, 38/255.0)
        white = (1.0, 1.0, 1.0)
        navy = (0.0, 0.0, 128/255.0)
        return LinearSegmentedColormap.from_list('firebrick_white_navy', [firebrick3, white, navy], N=n_colors)

    @staticmethod
    def prepare_heatmap_zscore(full_df: pd.DataFrame, only_student: Optional[str] = None) -> Dict[str, Any]:
        if full_df is None or full_df.empty:
            raise ValueError('No data')
        df = full_df.copy()
        # Required columns
        if 'Score' not in df.columns:
            raise ValueError('Score column not found')
        # Labels
        if 'ProblemLabel' not in df.columns and 'question_number' in df.columns:
            df['ProblemLabel'] = df['question_number']
        if 'ProblemLabel' not in df.columns:
            raise ValueError('ProblemLabel not found')
        # Compute per-problem z-score
        grp = df.groupby('ProblemLabel')['Score']
        mean = grp.transform('mean')
        std = grp.transform('std').replace(0, np.nan)
        df['Z'] = (df['Score'] - mean) / std
        df['Z'] = df['Z'].fillna(0.0)
        # Filter student if provided
        if only_student and only_student != 'All':
            # still build full column set for consistent x ordering
            names = [only_student]
        else:
            names = sorted(df['Name'].astype(str).unique().tolist())
        cols = sorted(df['ProblemLabel'].astype(str).unique().tolist())
        # Pivot to matrix
        piv = df.pivot_table(index='Name', columns='ProblemLabel', values='Z', aggfunc='mean').reindex(index=names, columns=cols).fillna(0.0)
        mat = piv.to_numpy()
        cmap = PlotDataService._diverging_cmap_firebrick_white_navy(50)
        # symmetric vmin/vmax for diverging colors
        vmax = float(np.nanmax(np.abs(mat))) if mat.size else 1.0
        vmax = max(vmax, 1.0)
        vmin = -vmax
        return {
            'matrix': mat,
            'row_labels': list(piv.index.astype(str)),
            'col_labels': cols,
            'cmap': cmap,
            'vmin': vmin,
            'vmax': vmax,
        }
