from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

import anndata as ad
import pandas as pd


def ensure_dirs(*paths: Path) -> None:
    for path in paths:
        path.mkdir(parents=True, exist_ok=True)


def _detect_id_column(df: pd.DataFrame) -> str | None:
    for column in ["cell_id", "CellID", "cell", "sample_id", "id"]:
        if column in df.columns:
            return column
    return None


def read_expression_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    id_col = _detect_id_column(df)
    if id_col is not None:
        df = df.set_index(id_col)
    if df.index.duplicated().any():
        df.index = [f"{idx}_{i}" for i, idx in enumerate(df.index)]
    df.columns = [str(column).strip().upper() for column in df.columns]
    return df


def write_anndata_from_df(df: pd.DataFrame, out_h5ad: Path) -> ad.AnnData:
    adata = ad.AnnData(df.astype(float))
    adata.obs_names = df.index.astype(str)
    adata.var_names = df.columns.astype(str)
    adata.write_h5ad(out_h5ad)
    return adata


def read_gene_sets_json(path: Path) -> Dict[str, list]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    return {key: [str(item).upper() for item in values] for key, values in payload.items()}


def safe_json_dump(payload: dict, out_path: Path) -> None:
    with out_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
