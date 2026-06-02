from __future__ import annotations

from importlib import resources
from pathlib import Path


def _resource_root():
    return resources.files("vcelltcm.resources")


def get_default_config_text(name: str = "mvp_hfref.yaml") -> str:
    return (_resource_root() / "config" / name).read_text(encoding="utf-8")


def get_template_text(name: str = "report_cn.html.j2") -> str:
    return (_resource_root() / "templates" / name).read_text(encoding="utf-8")


def write_default_config_file(output: Path, force: bool = False) -> Path:
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() and not force:
        raise FileExistsError(f"refusing to overwrite existing file: {output}")
    output.write_text(get_default_config_text(), encoding="utf-8")
    return output
