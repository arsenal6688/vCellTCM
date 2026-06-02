from __future__ import annotations

from typing import Dict

import pandas as pd


def _zscore(df: pd.DataFrame) -> pd.DataFrame:
    mean = df.mean(axis=0)
    std = df.std(axis=0).replace(0, 1.0)
    return (df - mean) / std


def _simple_gene_set_score(expr: pd.DataFrame, gene_sets: Dict[str, list]) -> pd.DataFrame:
    zscores = _zscore(expr)
    outputs = {}
    for pathway, genes in gene_sets.items():
        genes_use = [gene for gene in genes if gene in zscores.columns]
        if not genes_use:
            outputs[pathway] = pd.Series(0.0, index=expr.index)
            continue
        outputs[pathway] = zscores[genes_use].mean(axis=1)
    return pd.DataFrame(outputs)


def _try_decoupler(expr: pd.DataFrame, gene_sets: Dict[str, list]) -> pd.DataFrame | None:
    try:
        import decoupler as dc  # type: ignore
    except Exception:
        return None

    network_rows = []
    for source, genes in gene_sets.items():
        for gene in genes:
            if gene in expr.columns:
                network_rows.append({"source": source, "target": gene, "weight": 1.0})
    if not network_rows:
        return None

    network = pd.DataFrame(network_rows)
    try:
        acts = dc.run_wmean(
            mat=expr,
            net=network,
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


def compute_pathway_scores(expr: pd.DataFrame, gene_sets: Dict[str, list], prefer_decoupler: bool = True) -> pd.DataFrame:
    if prefer_decoupler:
        from_decoupler = _try_decoupler(expr, gene_sets)
        if from_decoupler is not None:
            return from_decoupler
    return _simple_gene_set_score(expr, gene_sets)


def average_pathway_vector(pathway_scores: pd.DataFrame) -> Dict[str, float]:
    return {column: float(pathway_scores[column].mean()) for column in pathway_scores.columns}


def apply_compound_direction_to_pathway(pathway_vector: Dict[str, float], direction: float, scale: float) -> Dict[str, float]:
    delta = direction * scale
    return {key: float(value + delta) for key, value in pathway_vector.items()}
