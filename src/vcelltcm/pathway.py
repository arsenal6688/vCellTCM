from __future__ import annotations

from typing import Dict

import numpy as np
import pandas as pd


def _zscore(df: pd.DataFrame) -> pd.DataFrame:
    mean = df.mean(axis=0)
    std = df.std(axis=0).replace(0, 1.0)
    return (df - mean) / std


def _simple_gene_set_score(expr: pd.DataFrame, gene_sets: Dict[str, list]) -> pd.DataFrame:
    z = _zscore(expr)
    out = {}
    for pathway, genes in gene_sets.items():
        genes_use = [g for g in genes if g in z.columns]
        if not genes_use:
            out[pathway] = pd.Series(0.0, index=expr.index)
            continue
        out[pathway] = z[genes_use].mean(axis=1)
    return pd.DataFrame(out)


def _try_decoupler(expr: pd.DataFrame, gene_sets: Dict[str, list]) -> pd.DataFrame | None:
    try:
        import decoupler as dc  # type: ignore
    except Exception:
        return None

    net_rows = []
    for source, genes in gene_sets.items():
        for g in genes:
            if g in expr.columns:
                net_rows.append({"source": source, "target": g, "weight": 1.0})
    if not net_rows:
        return None
    net = pd.DataFrame(net_rows)
    try:
        acts = dc.run_wmean(
            mat=expr,
            net=net,
            source="source",
            target="target",
            weight="weight",
            min_n=1,
            verbose=False,
        )
        if isinstance(acts, tuple):
            acts = acts[0]
        if isinstance(acts, pd.DataFrame):
            return acts.reindex(index=expr.index)
    except Exception:
        return None
    return None


def compute_pathway_scores(
    expr: pd.DataFrame,
    gene_sets: Dict[str, list],
    prefer_decoupler: bool = True,
) -> pd.DataFrame:
    if prefer_decoupler:
        via_dc = _try_decoupler(expr, gene_sets)
        if via_dc is not None:
            return via_dc
    return _simple_gene_set_score(expr, gene_sets)


def average_pathway_vector(pathway_scores: pd.DataFrame) -> Dict[str, float]:
    return {col: float(pathway_scores[col].mean()) for col in pathway_scores.columns}


def apply_compound_direction_to_pathway(
    pathway_vector: Dict[str, float],
    direction: float,
    scale: float,
) -> Dict[str, float]:
    # direction in [-1, 1], positive means rescuing
    delta = direction * scale
    return {k: float(v + delta) for k, v in pathway_vector.items()}

