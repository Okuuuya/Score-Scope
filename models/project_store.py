import json
import os
from typing import Any, Dict, Optional

import pandas as pd

from models.grade_dataset import GradeDataset
from models.comment_store import CommentStore
from models.answer_sheet_store import AnswerSheetStore


class ProjectStore:
    VERSION = 1

    @staticmethod
    def build_snapshot(dataset: GradeDataset, comments: CommentStore, answers: AnswerSheetStore) -> Dict[str, Any]:
        df = getattr(dataset, 'df', None)
        if df is None or not isinstance(df, pd.DataFrame) or df.empty:
            dataset_payload = {"columns": [], "records": []}
        else:
            dataset_payload = {
                "columns": list(df.columns),
                "records": df.to_dict(orient='records'),
            }
        # comments
        if hasattr(comments, 'to_dict'):
            comment_map = comments.to_dict()
        else:
            # fallback to internal
            comment_map = dict(getattr(comments, '_comments', {}))
        # answers
        proj_dir = answers.get_project_dir()
        if hasattr(answers, 'get_pdf_map'):
            pdf_map = answers.get_pdf_map()
        elif hasattr(answers, 'all_mappings'):
            pdf_map = answers.all_mappings()
        else:
            pdf_map = {}
        return {
            "version": ProjectStore.VERSION,
            "dataset": dataset_payload,
            "comments": comment_map,
            "project_dir": proj_dir,
            "answer_pdf_map": pdf_map,
        }

    @staticmethod
    def save_scproject(path: str, payload: Dict[str, Any]) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    @staticmethod
    def load_scproject(path: str) -> Dict[str, Any]:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)

    @staticmethod
    def apply_snapshot(dataset: GradeDataset, comments: CommentStore, answers: AnswerSheetStore, payload: Dict[str, Any]) -> None:
        ds = payload.get('dataset', {})
        columns = ds.get('columns', [])
        records = ds.get('records', [])
        if records:
            df = pd.DataFrame.from_records(records)
            # keep column order if provided
            if columns:
                for c in columns:
                    if c not in df.columns:
                        df[c] = None
                df = df[columns]
            dataset.df = df
        # comments
        c_map = payload.get('comments', {})
        if hasattr(comments, 'load_dict'):
            comments.load_dict(c_map)
        else:
            # replace internal map
            setattr(comments, '_comments', dict(c_map))
        # project directory
        pdir = payload.get('project_dir')
        if pdir:
            answers.set_project_dir(pdir)
        # pdf mappings
        m = payload.get('answer_pdf_map', {})
        if hasattr(answers, 'set_pdf_map'):
            answers.set_pdf_map(m)
        else:
            # fallback: set one-by-one if method exists
            try:
                for k, v in m.items():
                    answers.set_pdf_path(k, v)
            except Exception:
                pass
