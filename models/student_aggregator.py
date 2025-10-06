from typing import List

import pandas as pd


class StudentAggregator:
    """Builds extended per-student summary with category totals.

    For each student we compute:
      - overall Total, Max, Percentage
      - sum of scores by difficulty (prefix diff_*)
      - sum of scores by problem_type (prefix type_*)
      - sum of scores by field (prefix field_*)
    """
    def __init__(self, df: pd.DataFrame):
        self.df = df

    def build(self) -> pd.DataFrame:
        base = self.df.groupby(["StudentID", "Name"]).agg(
            Total=("Score", "sum"),
            Max=("MaxScore", "sum")
        ).reset_index()
        base["Percentage"] = base["Total"] / base["Max"] * 100

        def pivot_sum(column: str, prefix: str) -> pd.DataFrame:
            if column not in self.df.columns:
                return pd.DataFrame()
            pivot = self.df.pivot_table(
                index=["StudentID", "Name"],
                columns=column,
                values="Score",
                aggfunc="sum",
                fill_value=0
            )
            pivot.columns = [f"{prefix}{c}" for c in pivot.columns]
            return pivot.reset_index()

        parts: List[pd.DataFrame] = [base]
        parts.append(pivot_sum("difficulty", "diff_"))
        parts.append(pivot_sum("problem_type", "type_"))
        parts.append(pivot_sum("field", "field_"))

        # Merge sequentially
        from functools import reduce
        def merge(left, right):
            if right.empty:
                return left
            return pd.merge(left, right, on=["StudentID", "Name"], how="left")
        full = reduce(merge, parts)
        return full
