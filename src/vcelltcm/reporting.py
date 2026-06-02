from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

import pandas as pd
from jinja2 import Environment, FileSystemLoader


def render_cn_report(
    template_dir: Path,
    out_path: Path,
    metadata: Dict[str, str],
    damage_df: pd.DataFrame,
    rescue_df: pd.DataFrame,
    validated_df: pd.DataFrame,
    evidence_path: Path,
) -> None:
    env = Environment(loader=FileSystemLoader(str(template_dir)))
    tpl = env.get_template("report_cn.html.j2")

    evidence = {}
    if evidence_path.exists():
        with evidence_path.open("r", encoding="utf-8") as f:
            evidence = json.load(f)

    html = tpl.render(
        metadata=metadata,
        damage_top=damage_df.to_dict(orient="records"),
        rescue_top=rescue_df.to_dict(orient="records"),
        validated_top=validated_df.to_dict(orient="records"),
        evidence=evidence,
    )
    out_path.write_text(html, encoding="utf-8")

