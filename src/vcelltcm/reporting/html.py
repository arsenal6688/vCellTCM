from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

import pandas as pd
from jinja2 import Template

from .._resources import get_template_text


def render_cn_report(
    out_path: Path,
    metadata: Dict[str, str],
    damage_df: pd.DataFrame,
    rescue_df: pd.DataFrame,
    validated_df: pd.DataFrame,
    evidence_path: Path,
    template_name: str = "report_cn.html.j2",
    template_dir: Path | None = None,
) -> None:
    if template_dir is not None:
        candidate = template_dir / template_name
        if candidate.exists():
            template_text = candidate.read_text(encoding="utf-8")
        else:
            template_text = get_template_text(template_name)
    else:
        template_text = get_template_text(template_name)

    evidence = {}
    if evidence_path.exists():
        with evidence_path.open("r", encoding="utf-8") as handle:
            evidence = json.load(handle)

    template = Template(template_text)
    html = template.render(
        metadata=metadata,
        damage_top=damage_df.to_dict(orient="records"),
        rescue_top=rescue_df.to_dict(orient="records"),
        validated_top=validated_df.to_dict(orient="records"),
        evidence=evidence,
    )
    out_path.write_text(html, encoding="utf-8")
