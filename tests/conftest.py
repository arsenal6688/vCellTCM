from __future__ import annotations

import json
from pathlib import Path

import pytest


@pytest.fixture()
def sample_workspace(tmp_path: Path) -> Path:
    raw_dir = tmp_path / "data" / "raw"
    raw_dir.mkdir(parents=True)
    (tmp_path / "data" / "processed").mkdir(parents=True)
    (tmp_path / "results").mkdir(parents=True)

    (raw_dir / "hfref_expression.csv").write_text(
        "cell_id,ADRB1,AGTR1,ADORA1,AMPK\nhf_1,1.0,2.0,3.0,4.0\nhf_2,1.5,2.5,3.5,4.5\n",
        encoding="utf-8",
    )
    (raw_dir / "healthy_expression.csv").write_text(
        "cell_id,ADRB1,AGTR1,ADORA1,AMPK\nhe_1,0.8,1.8,2.8,3.8\nhe_2,1.1,2.1,3.1,4.1\n",
        encoding="utf-8",
    )
    (raw_dir / "gpcr_panel.csv").write_text("gene_symbol\nADRB1\nAGTR1\nADORA1\n", encoding="utf-8")
    (raw_dir / "compounds_raw.csv").write_text(
        "compound_id,name,smiles\ncmp1,compound-a,CCO\ncmp2,compound-b,CCC\n",
        encoding="utf-8",
    )
    (raw_dir / "energy_gene_sets.json").write_text(
        json.dumps({"energy_homeostasis": ["ADRB1", "AGTR1", "AMPK"]}, ensure_ascii=False),
        encoding="utf-8",
    )
    return tmp_path
