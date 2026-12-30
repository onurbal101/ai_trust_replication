"""Run the Python analysis and save its ten tables, JSON record and four SVGs."""

import os
import sys
from pathlib import Path


def run_analysis():
    project = Path(__file__).resolve().parent
    if Path.cwd().resolve() != project:
        raise SystemExit(f"Run trust.py from the extracted project folder: {project}")
    modules = str(project / "source" / "python")
    if modules not in sys.path:
        sys.path.insert(0, modules)
    os.environ.setdefault("MPLBACKEND", "Agg")

    from analysis import analyze, prepare_analysis, result_record
    from charts import render_figures
    from inputs import configuration, export_results, require

    settings = configuration()
    data = prepare_analysis(settings)
    results = analyze(data, settings)
    record = result_record(results, settings)
    figures = render_figures(results, settings)
    require(
        configuration() == settings, "Inputs changed during the analysis. Run again."
    )
    return export_results(record, figures=figures)


if __name__ == "__main__":
    paths = run_analysis()
    print(f"Saved {len(paths)} files in {os.path.commonpath(paths)}")
