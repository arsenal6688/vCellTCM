from __future__ import annotations

from typing import Dict

import numpy as np


def vector_distance(a: Dict[str, float], b: Dict[str, float], metric: str = "euclidean") -> float:
    keys = sorted(set(a.keys()) & set(b.keys()))
    if not keys:
        return 0.0
    vector_a = np.array([a[key] for key in keys], dtype=float)
    vector_b = np.array([b[key] for key in keys], dtype=float)
    if metric == "cosine":
        denom = (np.linalg.norm(vector_a) * np.linalg.norm(vector_b)) + 1e-8
        return float(1.0 - np.dot(vector_a, vector_b) / denom)
    return float(np.linalg.norm(vector_a - vector_b))


def compute_damage_score(disease: Dict[str, float], healthy: Dict[str, float], perturbed: Dict[str, float], metric: str = "euclidean") -> float:
    return vector_distance(perturbed, healthy, metric) - vector_distance(disease, healthy, metric)


def compute_rescue_score(perturbed: Dict[str, float], healthy: Dict[str, float], treated: Dict[str, float], metric: str = "euclidean") -> float:
    return vector_distance(perturbed, healthy, metric) - vector_distance(treated, healthy, metric)
