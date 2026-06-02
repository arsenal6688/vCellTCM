from __future__ import annotations

from pathlib import Path

import typer

from ._resources import get_default_config_text
from ._version import __version__
from .config import load_config, write_default_config
from .pipeline.runner import STEP_ORDER, run_all_steps, run_step

app = typer.Typer(help="vcelltcm command line interface")
pipeline_app = typer.Typer(help="Run the vcelltcm scientific workflow")
config_app = typer.Typer(help="Inspect or export bundled configuration files")

app.add_typer(pipeline_app, name="pipeline")
app.add_typer(config_app, name="config")


@app.command("version")
def version() -> None:
    """Print the installed package version."""
    typer.echo(__version__)


@pipeline_app.command("run")
def pipeline_run(
    step: str | None = typer.Option(None, "--step", help="Run one step, for example 01 or 12."),
    run_all: bool = typer.Option(False, "--all", help="Run the entire pipeline."),
    config: Path | None = typer.Option(
        None,
        "--config",
        exists=True,
        file_okay=True,
        dir_okay=False,
        resolve_path=True,
        help="Path to a pipeline YAML config. Defaults to the bundled config.",
    ),
    workdir: Path = typer.Option(
        Path("."),
        "--workdir",
        file_okay=False,
        dir_okay=True,
        resolve_path=True,
        help="Project root used to resolve relative data/results paths.",
    ),
) -> None:
    """Run one pipeline step or all pipeline steps."""
    if run_all and step is not None:
        raise typer.BadParameter("Use either --all or --step, not both.")
    if not run_all and step is None:
        raise typer.BadParameter("Provide --step or pass --all.")

    cfg = load_config(config, project_root=workdir)
    if run_all:
        run_all_steps(cfg)
        typer.echo("[vcelltcm] pipeline completed")
        return

    assert step is not None
    run_step(step, cfg)
    typer.echo(f"[vcelltcm] step {step} completed")


@pipeline_app.command("list-steps")
def list_steps() -> None:
    """List available numbered workflow steps."""
    for step_id in STEP_ORDER:
        typer.echo(step_id)


@config_app.command("show-default")
def show_default() -> None:
    """Print the bundled default YAML configuration."""
    typer.echo(get_default_config_text(), nl=False)


@config_app.command("write-default")
def write_default(
    output: Path = typer.Option(
        Path("config/mvp_hfref.yaml"),
        "--output",
        file_okay=True,
        dir_okay=False,
        resolve_path=True,
        help="Destination path for the bundled config.",
    ),
    force: bool = typer.Option(False, "--force", help="Overwrite the destination if it already exists."),
) -> None:
    """Write the bundled default YAML configuration to disk."""
    dest = write_default_config(output, force=force)
    typer.echo(f"[vcelltcm] wrote default config to {dest}")


if __name__ == "__main__":
    app()

