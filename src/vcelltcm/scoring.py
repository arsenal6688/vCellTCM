from __future__ import annotations

from typing import Dict

import numpy as np


def vector_distance(a: Dict[str, float], b: Dict[str, float], metric: str = "euclidean") -> float:
    keys = sorted(set(a.keys()) & set(b.keys()))
    if not keys:
        return 0.0
    va = np.array([a[k] for k in keys], dtype=float)
    vb = np.array([b[k] for k in keys], dtype=float)
    if metric == "cosine":
        denom = (np.linalg.norm(va) * np.linalg.norm(vb)) + 1e-8
        return float(1.0 - np.dot(va, vb) / denom)
    return float(np.linalg.norm(va - vb))


def compute_damage_score(
    disease: Dict[str, float],
    healthy: Dict[str, float],
    perturbed: Dict[str, float],
    metric: str = "euclidean",
) -> float:
    return vector_distance(perturbed, healthy, metric) - vector_distance(disease, healthy, metric)


def compute_rescue_score(
    perturbed: Dict[str, float],
    healthy: Dict[str, float],
    treated: Dict[str, float],
    metric: str = "euclidean",
) -> float:
    return vector_distance(perturbed, healthy, metric) - vector_distance(treated, healthy, metric)

