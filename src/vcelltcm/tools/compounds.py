from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd


def standardize_compounds(compounds: pd.DataFrame) -> pd.DataFrame:
    try:
        from rdkit import Chem  # type: ignore
        from rdkit.Chem import Descriptors  # type: ignore
    except Exception as exc:
        raise RuntimeError("RDKit is required for compound standardization.") from exc

    rows = []
    for _, row in compounds.iterrows():
        smiles = str(row.get("smiles", "")).strip()
        compound_id = str(row.get("compound_id", row.get("id", ""))).strip()
        if not smiles:
            continue
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            continue
        canon = Chem.MolToSmiles(mol, canonical=True)
        rows.append(
            {
                "compound_id": compound_id or canon,
                "name": str(row.get("name", compound_id or canon)),
                "smiles": smiles,
                "smiles_canonical": canon,
                "mw": float(Descriptors.MolWt(mol)),
                "logp": float(Descriptors.MolLogP(mol)),
                "hbd": int(Descriptors.NumHDonors(mol)),
                "hba": int(Descriptors.NumHAcceptors(mol)),
            }
        )
    return pd.DataFrame(rows).drop_duplicates(subset=["smiles_canonical"]).reset_index(drop=True)


def _fp_similarity(smiles_a: str, smiles_b: str) -> float:
    try:
        from rdkit import Chem, DataStructs  # type: ignore
        from rdkit.Chem import AllChem  # type: ignore
    except Exception:
        return 0.0
    mol_a = Chem.MolFromSmiles(smiles_a)
    mol_b = Chem.MolFromSmiles(smiles_b)
    if mol_a is None or mol_b is None:
        return 0.0
    fp_a = AllChem.GetMorganFingerprintAsBitVect(mol_a, 2, nBits=2048)
    fp_b = AllChem.GetMorganFingerprintAsBitVect(mol_b, 2, nBits=2048)
    return float(DataStructs.TanimotoSimilarity(fp_a, fp_b))


def _vina_executable_available() -> bool:
    return shutil.which("vina") is not None


def _dock_with_vina_exec(receptor_pdbqt: Path, ligand_pdbqt: Path, exhaustiveness: int, num_modes: int) -> float | None:
    if not _vina_executable_available():
        return None
    if not receptor_pdbqt.exists() or not ligand_pdbqt.exists():
        return None

    out_pdbqt = tempfile.NamedTemporaryFile(suffix=".pdbqt", delete=False).name
    log_file = tempfile.NamedTemporaryFile(suffix=".log", delete=False).name
    command = [
        "vina",
        "--receptor",
        str(receptor_pdbqt),
        "--ligand",
        str(ligand_pdbqt),
        "--exhaustiveness",
        str(exhaustiveness),
        "--num_modes",
        str(num_modes),
        "--out",
        out_pdbqt,
        "--log",
        log_file,
    ]
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except Exception:
        return None

    try:
        with open(log_file, "r", encoding="utf-8", errors="ignore") as handle:
            for line in handle:
                stripped = line.strip()
                if stripped.startswith("1 "):
                    parts = stripped.split()
                    if len(parts) >= 2:
                        return float(parts[1])
    except Exception:
        return None
    return None


def compute_compound_gpcr_scores(
    compounds_clean: pd.DataFrame,
    priority_gpcr: List[str],
    known_ligands: pd.DataFrame | None,
    receptor_structures_dir: Path,
    vina_exhaustiveness: int,
    vina_num_modes: int,
) -> pd.DataFrame:
    known_map: Dict[str, List[str]] = {}
    if known_ligands is not None and not known_ligands.empty:
        for gpcr, group in known_ligands.groupby("gpcr"):
            known_map[str(gpcr).upper()] = [str(value) for value in group["smiles"].dropna().tolist()]

    rows = []
    for _, row in compounds_clean.iterrows():
        compound_id = row["compound_id"]
        smiles = row["smiles_canonical"]
        ligand_pdbqt = Path(str(row["pdbqt_path"])) if "pdbqt_path" in row and pd.notna(row["pdbqt_path"]) else None

        for gpcr in priority_gpcr:
            refs = known_map.get(gpcr.upper(), [])
            if refs:
                similarity = max(_fp_similarity(smiles, ref) for ref in refs)
            else:
                similarity = float(np.clip(1.0 - abs(float(row["mw"]) - 350.0) / 350.0, 0.0, 1.0))

            receptor_pdbqt = receptor_structures_dir / f"{gpcr}.pdbqt"
            docking = None
            if ligand_pdbqt is not None:
                docking = _dock_with_vina_exec(
                    receptor_pdbqt=receptor_pdbqt,
                    ligand_pdbqt=ligand_pdbqt,
                    exhaustiveness=vina_exhaustiveness,
                    num_modes=vina_num_modes,
                )

            if docking is None:
                docking_norm = 0.5
                docking_source = "fallback_no_vina_or_pdbqt"
            else:
                docking_norm = float(np.clip((12.0 - abs(docking)) / 12.0, 0.0, 1.0))
                docking_source = "vina"

            direction = float(np.clip((similarity - 0.4) * 2.0, -1.0, 1.0))
            effect = float(np.clip(0.6 * similarity + 0.4 * docking_norm, 0.0, 1.0) * direction)

            rows.append(
                {
                    "compound_id": compound_id,
                    "name": row["name"],
                    "smiles_canonical": smiles,
                    "gpcr": gpcr,
                    "similarity_score": similarity,
                    "docking_score_raw": docking,
                    "docking_score_norm": docking_norm,
                    "docking_source": docking_source,
                    "direction_score": direction,
                    "gpcr_effect_score": effect,
                }
            )
    return pd.DataFrame(rows)
