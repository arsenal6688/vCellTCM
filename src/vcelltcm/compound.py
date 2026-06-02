from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd


def standardize_compounds(compounds: pd.DataFrame) -> pd.DataFrame:
    try:
        from rdkit import Chem  # type: ignore
        from rdkit.Chem import Descriptors  # type: ignore
    except Exception as e:
        raise RuntimeError("RDKit is required for compound standardization.") from e

    rows = []
    for _, row in compounds.iterrows():
        smiles = str(row.get("smiles", "")).strip()
        cid = str(row.get("compound_id", row.get("id", ""))).strip()
        if not smiles:
            continue
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            continue
        canon = Chem.MolToSmiles(mol, canonical=True)
        rows.append(
            {
                "compound_id": cid or canon,
                "name": str(row.get("name", cid or canon)),
                "smiles": smiles,
                "smiles_canonical": canon,
                "mw": float(Descriptors.MolWt(mol)),
                "logp": float(Descriptors.MolLogP(mol)),
                "hbd": int(Descriptors.NumHDonors(mol)),
                "hba": int(Descriptors.NumHAcceptors(mol)),
            }
        )
    out = pd.DataFrame(rows).drop_duplicates(subset=["smiles_canonical"]).reset_index(drop=True)
    return out


def _fp_similarity(smiles_a: str, smiles_b: str) -> float:
    try:
        from rdkit import Chem, DataStructs  # type: ignore
        from rdkit.Chem import AllChem  # type: ignore
    except Exception:
        return 0.0
    ma = Chem.MolFromSmiles(smiles_a)
    mb = Chem.MolFromSmiles(smiles_b)
    if ma is None or mb is None:
        return 0.0
    fpa = AllChem.GetMorganFingerprintAsBitVect(ma, 2, nBits=2048)
    fpb = AllChem.GetMorganFingerprintAsBitVect(mb, 2, nBits=2048)
    return float(DataStructs.TanimotoSimilarity(fpa, fpb))


def _vina_executable_available() -> bool:
    return shutil.which("vina") is not None


def _dock_with_vina_exec(receptor_pdbqt: Path, ligand_pdbqt: Path, exhaustiveness: int, num_modes: int) -> float | None:
    if not _vina_executable_available():
        return None
    if not receptor_pdbqt.exists() or not ligand_pdbqt.exists():
        return None
    out_pdbqt = tempfile.NamedTemporaryFile(suffix=".pdbqt", delete=False).name
    log_file = tempfile.NamedTemporaryFile(suffix=".log", delete=False).name
    cmd = [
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
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except Exception:
        return None

    best_energy = None
    try:
        with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if line.startswith("1 "):
                    parts = line.split()
                    if len(parts) >= 2:
                        best_energy = float(parts[1])
                        break
    except Exception:
        return None
    return best_energy


def compute_compound_gpcr_scores(
    compounds_clean: pd.DataFrame,
    priority_gpcr: List[str],
    known_ligands: pd.DataFrame | None,
    receptor_structures_dir: Path,
    vina_exhaustiveness: int,
    vina_num_modes: int,
) -> pd.DataFrame:
    """
    Output score columns:
    - similarity_score: similarity to known ligands for target GPCR
    - docking_score_raw: Vina energy if available (lower is better)
    - direction_score: heuristic agonist(+)/antagonist(-) tendency proxy
    - gpcr_effect_score: combined score in [-1, 1]
    """
    known_map: Dict[str, List[str]] = {}
    if known_ligands is not None and not known_ligands.empty:
        for gpcr, grp in known_ligands.groupby("gpcr"):
            known_map[str(gpcr).upper()] = [str(x) for x in grp["smiles"].dropna().tolist()]

    out_rows = []
    for _, row in compounds_clean.iterrows():
        cid = row["compound_id"]
        smi = row["smiles_canonical"]
        ligand_pdbqt = Path(str(row["pdbqt_path"])) if "pdbqt_path" in row and pd.notna(row["pdbqt_path"]) else None

        for gpcr in priority_gpcr:
            refs = known_map.get(gpcr.upper(), [])
            if refs:
                sim = max(_fp_similarity(smi, ref) for ref in refs)
            else:
                # No known ligands file: weak prior from drug-likeness proxy.
                sim = float(np.clip(1.0 - abs(float(row["mw"]) - 350.0) / 350.0, 0.0, 1.0))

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
                # Map energy to (0,1), better docking (more negative) -> higher score
                docking_norm = float(np.clip((12.0 - abs(docking)) / 12.0, 0.0, 1.0))
                docking_source = "vina"

            direction = float(np.clip((sim - 0.4) * 2.0, -1.0, 1.0))
            effect = float(np.clip(0.6 * sim + 0.4 * docking_norm, 0.0, 1.0) * direction)

            out_rows.append(
                {
                    "compound_id": cid,
                    "name": row["name"],
                    "smiles_canonical": smi,
                    "gpcr": gpcr,
                    "similarity_score": sim,
                    "docking_score_raw": docking,
                    "docking_score_norm": docking_norm,
                    "docking_source": docking_source,
                    "direction_score": direction,
                    "gpcr_effect_score": effect,
                }
            )
    return pd.DataFrame(out_rows)

