"""Command-line interface for enzyme-fit."""

from __future__ import annotations

from pathlib import Path

import typer

from enzyme_fit.citation import CITATION_APA, CITATION_BIBTEX
from enzyme_fit.data import load_kinetics_csv
from enzyme_fit.models import classify_kinetics, fit_all, select_best_model
from enzyme_fit.report import export_json, save_report

app = typer.Typer(
    name="enzyme-fit",
    help="Fit Michaelis-Menten and substrate-inhibition enzyme kinetics models to initial-velocity data.",
    add_completion=False,
)


@app.command()
def fit(
    csv_path: Path = typer.Argument(..., help="Path to the input CSV (columns: substrate, velocity[, velocity_std])."),
    output: Path = typer.Option(Path("report"), "--output", "-o", help="Output path stem (no extension)."),
    models: str = typer.Option(
        "MichaelisMenten,Haldane", "--models", help="Comma-separated list of models to fit."
    ),
    formats: str = typer.Option("pdf,png", "--formats", help="Comma-separated report formats to save."),
) -> None:
    """Fit enzyme kinetics models to CSV data and generate a report."""
    data = load_kinetics_csv(csv_path)
    model_names = tuple(m.strip() for m in models.split(","))
    results = fit_all(data, model_names)
    best = select_best_model(results)

    fmt_tuple = tuple(f.strip() for f in formats.split(","))
    saved_paths = save_report(data, results, best, output, fmt_tuple)
    json_path = export_json(data, results, best, output)

    typer.echo(f"Fitted {len(results)} model(s) on {len(data)} data points.")
    for r in results:
        marker = " <- best (lowest AIC)" if r.model_name == best.model_name else ""
        typer.echo(f"  {r.model_name}: R2={r.r2:.4f}  RMSE={r.rmse:.4f}  AIC={r.aic:.2f}{marker}")
    typer.echo(f"Kinetics ({best.model_name}): {classify_kinetics(best, data)}")
    typer.echo("Saved: " + ", ".join(str(p) for p in [*saved_paths, json_path]))


@app.command()
def cite() -> None:
    """Print citation information (APA + BibTeX)."""
    typer.echo(CITATION_APA)
    typer.echo("")
    typer.echo(CITATION_BIBTEX)


@app.command()
def gui() -> None:
    """Launch the desktop GUI (requires the 'gui' extra: pip install enzyme-fit[gui])."""
    try:
        from enzyme_fit.gui import main as gui_main
    except ImportError as exc:
        typer.echo(
            "The GUI requires customtkinter. Install it with:\n"
            "  pip install enzyme-fit[gui]"
        )
        raise typer.Exit(code=1) from exc
    gui_main()


if __name__ == "__main__":
    app()
