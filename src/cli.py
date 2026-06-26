"""
src/cli.py
===========
Typer CLI — main entry point for all project commands.

Usage:
    rr --help
    rr pipeline run --stage 1
    rr pipeline run --all
    rr data manifest
    rr ingest sentinel --year 2023
    rr ingest osm
    rr serve
"""

from __future__ import annotations

import sys
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from src.utils.logger import setup_logging

app = typer.Typer(
    name="rr",
    help="Road Resilience — ISRO BAH 2026 pipeline CLI",
    rich_markup_mode="rich",
)
pipeline_app = typer.Typer(help="Pipeline stage commands")
ingest_app = typer.Typer(help="Data ingestion commands")
data_app = typer.Typer(help="Data management commands")

app.add_typer(pipeline_app, name="pipeline")
app.add_typer(ingest_app, name="ingest")
app.add_typer(data_app, name="data")

console = Console()


# ── Pipeline Commands ─────────────────────────────────────────────────────────

STAGE_MODULES = {
    1: ("src.pipeline.stage_01_ingest", "run"),
    2: ("src.pipeline.stage_02_preprocess", "run"),
    3: ("src.pipeline.stage_03_train", "run"),
    4: ("src.pipeline.stage_04_predict", "run"),
    5: ("src.pipeline.stage_05_postprocess", "run"),
    6: ("src.pipeline.stage_06_graph", "run"),
    7: ("src.pipeline.stage_07_analyse", "run"),
}

STAGE_NAMES = {
    1: "Data Ingestion",
    2: "Preprocessing",
    3: "Model Training",
    4: "Inference / Prediction",
    5: "Post-processing",
    6: "Graph Construction",
    7: "Analysis & Export",
}


@pipeline_app.command("run")
def pipeline_run(
    stage: Optional[int] = typer.Option(None, "--stage", "-s", min=1, max=7, help="Run a specific stage"),
    all_stages: bool = typer.Option(False, "--all", "-a", help="Run all stages 1-7"),
) -> None:
    """Run pipeline stage(s)."""
    setup_logging()

    if not stage and not all_stages:
        console.print("[red]Specify --stage N (1-7) or --all[/red]")
        raise typer.Exit(1)

    stages_to_run = list(range(1, 8)) if all_stages else [stage]

    for s in stages_to_run:
        module_path, fn_name = STAGE_MODULES[s]
        console.print(f"\n[bold cyan]▶ Stage {s}: {STAGE_NAMES[s]}[/bold cyan]")

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task(f"Running stage {s}…", total=None)
            try:
                import importlib
                mod = importlib.import_module(module_path)
                result = getattr(mod, fn_name)()
                progress.stop()
                console.print(f"[green]✓ Stage {s} complete[/green]")
                if isinstance(result, dict):
                    for k, v in result.items():
                        console.print(f"  {k}: {v}")
            except Exception as exc:
                progress.stop()
                console.print(f"[red]✗ Stage {s} failed: {exc}[/red]")
                raise typer.Exit(1)


# ── Ingest Commands ───────────────────────────────────────────────────────────

@ingest_app.command("sentinel")
def ingest_sentinel(
    year: int = typer.Option(2023, "--year", "-y"),
    skip: bool = typer.Option(False, "--skip-sentinel"),
) -> None:
    """Download Sentinel-2 scenes for Bengaluru."""
    from src.ingestion.sentinel_downloader import download_bengaluru_scenes
    paths = download_bengaluru_scenes(year=year)
    console.print(f"[green]✓ {len(paths)} scenes downloaded[/green]")


@ingest_app.command("osm")
def ingest_osm() -> None:
    """Fetch OpenStreetMap road network for Bengaluru."""
    from src.ingestion.osm_fetcher import fetch_bengaluru_osm
    G = fetch_bengaluru_osm()
    console.print(f"[green]✓ OSM graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges[/green]")


# ── Data Commands ─────────────────────────────────────────────────────────────

@data_app.command("manifest")
def data_manifest() -> None:
    """Print a summary of the data manifest."""
    import json
    from src.config.paths import PATHS

    if not PATHS.data_manifest.exists():
        console.print("[yellow]No data manifest found. Run 'make download' first.[/yellow]")
        return

    with open(PATHS.data_manifest) as f:
        manifest = json.load(f)

    table = Table(title="Data Manifest", style="cyan")
    table.add_column("Source", style="bold")
    table.add_column("Files")
    table.add_column("Status")

    for source, entries in manifest.items():
        n = len(entries) if isinstance(entries, dict) else 1
        table.add_row(source, str(n), "[green]✓[/green]")

    console.print(table)


# ── Serve Command ─────────────────────────────────────────────────────────────

@app.command()
def serve(
    host: str = typer.Option("0.0.0.0", "--host"),
    port: int = typer.Option(8000, "--port"),
    reload: bool = typer.Option(False, "--reload"),
) -> None:
    """Start the FastAPI production server."""
    import uvicorn
    uvicorn.run(
        "src.api.main:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info",
    )


if __name__ == "__main__":
    app()
