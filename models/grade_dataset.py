from typing import Optional, List

import pandas as pd

REQUIRED_COLUMNS = [
    "StudentID", "Name", "ProblemID", "ProblemLabel", "MaxScore", "Score"
]

class GradeDataset:
    """Holds the grade data and provides summary and per-student access.

    Now also supports a wide 'demodata' format which is transformed
    into the internal long form with REQUIRED_COLUMNS plus category
    columns: difficulty, problem_type, field.
    """
    def __init__(self):
        self.df: Optional[pd.DataFrame] = None
        self.file_path: Optional[str] = None

    def load_csv(self, path: str) -> None:
        """Load and validate a CSV file.

        Auto-detects and parses the demodata wide format if the required
        columns are not present.
        """
        try:
            df = pd.read_csv(path)
        except Exception as e:
            raise ValueError(f"Failed to read CSV: {e}")

        missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
        if missing:
            # Try demodata wide format parse
            parsed = self._try_parse_demodata(path)
            if parsed is None:
                raise ValueError(f"Missing required columns: {missing}")
            df = parsed
        self.df = df
        self.file_path = path

    # --- editing & saving ---
    def update_score(self, problem_label: str, student_name: str, new_score: float) -> None:
        """Update a single score in the long dataframe.

        If multiple rows match (same problem & student), they will be updated collectively.
        """
        if self.df is None:
            raise ValueError("No data loaded.")
        mask = (self.df['ProblemLabel'].astype(str) == str(problem_label)) & (self.df['Name'].astype(str) == str(student_name))
        if not mask.any():
            raise ValueError(f"No matching row for ProblemLabel={problem_label}, Name={student_name}")
        self.df.loc[mask, 'Score'] = float(new_score)

    def to_wide_dataframe(self) -> pd.DataFrame:
        """Return a wide-format DataFrame similar to demodata.csv (without top meta rows).

        Columns: question_number, difficulty, problem type, field, point, <student names...>
        Values: per-problem scores for each student.
        """
        if self.df is None:
            raise ValueError("No data loaded.")
        df = self.df.copy()
        # Ensure columns exist
        if 'problem_type' not in df.columns and 'problem type' in df.columns:
            df['problem_type'] = df['problem type']
        # Resolve problem metadata per ProblemLabel
        meta_cols = ['ProblemLabel', 'difficulty', 'problem_type', 'field']
        for c in meta_cols:
            if c not in df.columns and c != 'problem_type':
                df[c] = ''
        meta = df.groupby('ProblemLabel').agg(
            difficulty=('difficulty', 'first'),
            problem_type=('problem_type', 'first'),
            field=('field', 'first'),
            point=('MaxScore', 'max')
        ).reset_index().rename(columns={'ProblemLabel': 'question_number', 'problem_type': 'problem type'})
        # Pivot scores by Name
        pivot = df.pivot_table(index='ProblemLabel', columns='Name', values='Score', aggfunc='sum', fill_value=0).reset_index()
        pivot = pivot.rename(columns={'ProblemLabel': 'question_number'})
        # Merge meta and scores
        wide = pd.merge(meta, pivot, on='question_number', how='left')
        # Order columns: base + students
        base_cols = ['question_number', 'difficulty', 'problem type', 'field', 'point']
        student_cols = [c for c in wide.columns if c not in base_cols]
        wide = wide[base_cols + student_cols]
        # Sort by question_number (as string)
        wide = wide.sort_values('question_number').reset_index(drop=True)
        return wide

    def save_to_csv(self, path: Optional[str] = None, wide: bool = True) -> None:
        """Save current dataset back to CSV. If wide=True, save in demodata-like wide format."""
        if self.df is None:
            raise ValueError("No data loaded.")
        out = path or self.file_path
        if not out:
            raise ValueError("No file path to save.")
        if wide:
            wide_df = self.to_wide_dataframe()
            wide_df.to_csv(out, index=False)
        else:
            self.df.to_csv(out, index=False)

    def _try_parse_demodata(self, path: str) -> Optional[pd.DataFrame]:
        """Attempt to parse wide demodata format. Returns long DataFrame or None."""
        try:
            raw = pd.read_csv(path, header=None)
        except Exception:
            return None
        # Find header row containing 'question_number'
        header_idx = None
        for i in range(len(raw)):
            if str(raw.iloc[i, 0]).strip() == 'question_number':
                header_idx = i
                break
        if header_idx is None:
            return None
        # Identify metadata rows (student_id, date, group) by value in column 4
        def find_row(label: str) -> Optional[int]:
            for i in range(header_idx):
                if any(str(cell).strip() == label for cell in raw.iloc[i].tolist()):
                    return i
            return None
        student_id_row = find_row('student_id')
        # Build student names list from header row starting col 5
        header_row = raw.iloc[header_idx]
        student_names: List[str] = [str(x).strip() for x in header_row[5:] if str(x).strip() != '' and str(x) != 'nan']
        if not student_names:
            return None
        # Student IDs if present
        if student_id_row is not None:
            sid_series = raw.iloc[student_id_row, 5:5+len(student_names)]
            student_ids = [str(x).strip() for x in sid_series]
        else:
            student_ids = [str(i+1) for i in range(len(student_names))]
        # Build long rows
        records = []
        for r in range(header_idx + 1, len(raw)):
            row = raw.iloc[r]
            qnum = str(row[0]).strip()
            if qnum == 'nan' or qnum == '':
                continue
            difficulty = str(row[1]).strip()
            problem_type = str(row[2]).strip().replace(' ', '_')  # normalize
            field = str(row[3]).strip()
            try:
                max_score = float(row[4])
            except Exception:
                max_score = None
            for idx, (sid, name) in enumerate(zip(student_ids, student_names)):
                col_idx = 5 + idx
                try:
                    val = row[col_idx]
                except Exception:
                    val = 0
                try:
                    score = float(val)
                except Exception:
                    score = 0.0
                records.append({
                    'StudentID': sid,
                    'Name': name,
                    'ProblemID': qnum,
                    'ProblemLabel': qnum,
                    'MaxScore': max_score if max_score is not None else score,  # fallback
                    'Score': score,
                    'difficulty': difficulty,
                    'problem_type': problem_type,
                    'field': field,
                })
        if not records:
            return None
        df_long = pd.DataFrame.from_records(records)
        # Ensure numeric
        for c in ['MaxScore', 'Score']:
            df_long[c] = pd.to_numeric(df_long[c], errors='coerce').fillna(0)
        return df_long

    def summary_by_student(self) -> pd.DataFrame:
        """Return summary table: StudentID, Name, Total, Max, Percentage."""
        if self.df is None:
            raise ValueError("No data loaded.")
        grouped = self.df.groupby(["StudentID", "Name"]).agg(
            Total=("Score", "sum"),
            Max=("MaxScore", "sum")
        ).reset_index()
        grouped["Percentage"] = grouped["Total"] / grouped["Max"] * 100
        return grouped

    def aggregated_summary(self) -> pd.DataFrame:
        """Return extended per-student aggregates across difficulty, problem_type, field."""
        if self.df is None:
            raise ValueError("No data loaded.")
        from .student_aggregator import StudentAggregator
        return StudentAggregator(self.df).build()

    def scores_for_student(self, student_id) -> pd.DataFrame:
        """Return all problem scores for a student."""
        if self.df is None:
            raise ValueError("No data loaded.")
        return self.df[self.df["StudentID"] == student_id].copy()
