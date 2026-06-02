from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from vcelltcm.cli import app


def test_show_default_config() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["config", "show-default"])
    assert result.exit_code == 0
    assert "project_name" in result.stdout


def test_write_default_config(tmp_path: Path) -> None:
    runner = CliRunner()
    output = tmp_path / "config" / "mvp_hfref.yaml"
    result = runner.invoke(app, ["config", "write-default", "--output", str(output)])
    assert result.exit_code == 0
    assert output.exists()


def test_pipeline_run_dispatch(monkeypatch, tmp_path: Path) -> None:
    called = {}

    def fake_run_step(step, cfg):
        called["step"] = step
        called["root"] = cfg.project_root

    monkeypatch.setattr("vcelltcm.cli.run_step", fake_run_step)

    config = tmp_path / "cfg.yaml"
    config.write_text("metadata: {}\n", encoding="utf-8")

    runner = CliRunner()
    result = runner.invoke(app, ["pipeline", "run", "--step", "01", "--config", str(config), "--workdir", str(tmp_path)])
    assert result.exit_code == 0
    assert called["step"] == "01"
    assert called["root"] == tmp_path.resolve()
