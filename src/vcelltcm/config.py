from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

import yaml

from ._resources import get_default_config_text, write_default_config_file


@dataclass
class Paths:
    raw_dir: str = "data/raw"
    processed_dir: str = "data/processed"
    results_dir: str = "results"
    templates_dir: str = "templates"

    hfref_expression: str = "hfref_expression.csv"
    healthy_expression: str = "healthy_expression.csv"
    gpcr_panel: str = "gpcr_panel.csv"
    compounds_raw: str = "compounds_raw.csv"
    energy_gene_sets: str = "energy_gene_sets.json"
    known_ligands: str = "known_ligands.csv"
    receptor_structures_dir: str = "data/raw/receptors"


@dataclass
class Params:
    random_seed: int = 42
    gpcr_targets: List[str] = field(default_factory=lambda: ["ADRB1", "AGTR1", "ADORA1"])
    n_virtual_cells: int = 1000
    virtual_population_backend: str = "scvi"
    perturbation_backend: str = "rule"
    overexpression_fold_change: float = 2.0
    perturb_success_fc_threshold: float = 2.0
    top_damage_gpcr_k: int = 2
    top_compounds_k: int = 10
    damage_distance_metric: str = "euclidean"
    rescue_distance_metric: str = "euclidean"
    compound_direction_scale: float = 0.30
    rule_signal_noise: float = 0.03
    vina_exhaustiveness: int = 8
    vina_num_modes: int = 8
    rescue_apply_topn_per_gpcr: int = 20


@dataclass
class PipelineConfig:
    paths: Paths = field(default_factory=Paths)
    params: Params = field(default_factory=Params)
    metadata: Dict[str, str] = field(default_factory=dict)
    project_root: Path = field(default_factory=lambda: Path(".").resolve())
    config_path: Path | None = None

    def resolve_path(self, value: str | Path) -> Path:
        path = Path(value)
        if path.is_absolute():
            return path
        return (self.project_root / path).resolve()

    @property
    def raw_dir(self) -> Path:
        return self.resolve_path(self.paths.raw_dir)

    @property
    def processed_dir(self) -> Path:
        return self.resolve_path(self.paths.processed_dir)

    @property
    def results_dir(self) -> Path:
        return self.resolve_path(self.paths.results_dir)

    @property
    def templates_dir(self) -> Path:
        return self.resolve_path(self.paths.templates_dir)

    @property
    def receptor_structures_dir(self) -> Path:
        return self.resolve_path(self.paths.receptor_structures_dir)


def _merge_dataclass(dc_obj, payload: dict):
    for key, value in payload.items():
        if hasattr(dc_obj, key):
            setattr(dc_obj, key, value)
    return dc_obj


def load_config(path: str | Path | None = None, project_root: str | Path | None = None) -> PipelineConfig:
    cfg = PipelineConfig()
    cfg.project_root = Path(project_root).resolve() if project_root is not None else Path.cwd().resolve()

    if path is None:
        payload = yaml.safe_load(get_default_config_text()) or {}
        cfg.config_path = None
    else:
        cfg.config_path = Path(path).resolve()
        with cfg.config_path.open("r", encoding="utf-8") as f:
            payload = yaml.safe_load(f) or {}

    if "paths" in payload:
        _merge_dataclass(cfg.paths, payload["paths"])
    if "params" in payload:
        _merge_dataclass(cfg.params, payload["params"])
    if "metadata" in payload and isinstance(payload["metadata"], dict):
        cfg.metadata = payload["metadata"]
    return cfg


def write_default_config(output: str | Path, force: bool = False) -> Path:
    return write_default_config_file(Path(output), force=force)

