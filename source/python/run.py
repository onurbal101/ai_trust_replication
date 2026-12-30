import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from compare import compare_files
from execute import execute_notebook
from frequencies import write_trials
from inputs import checksum, configuration, require, run_stamp, save_json
from reports import render

ROOT = Path(__file__).resolve().parents[2]


def r_report(stage, output):
    command = os.environ.get("TRUST_RSCRIPT", "Rscript")
    require(
        shutil.which(command),
        "Install R or set TRUST_RSCRIPT to the full Rscript path.",
    )
    environment = dict(
        os.environ, TRUST_RESULTS=str(output), TRUST_KNIT_STAGE=str(stage)
    )
    subprocess.run(
        [command, "--vanilla", "source/r/knit.r"], env=environment, check=True
    )
    return stage / "raw_r.html"


def run(mode):
    settings = configuration()
    runs = ROOT / "output" / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    stamp = run_stamp()
    target = runs / stamp
    with tempfile.TemporaryDirectory(dir=runs) as folder:
        stage = Path(folder) / "results"
        output, reports, checks = (
            stage / name for name in ("tables", "reports", "verification")
        )
        for directory in (output, reports, checks):
            directory.mkdir(parents=True)
        write_trials(settings, output / "trial_category_frequencies.csv")
        if mode in ("both", "r"):
            print("Running R Markdown and the paper GLMMs.", flush=True)
            render("r", r_report(Path(folder), output), output, reports)
        if mode in ("both", "python"):
            print("Running the Python notebook.", flush=True)
            notebook = reports / "trust.ipynb"
            execute_notebook(notebook, output)
            render("python", notebook, output, reports)
        if mode == "both":
            save_json(checks / "comparison.json", compare_files(output, settings))
        require(
            configuration()["metadata"] == settings["metadata"],
            "Inputs changed while running.",
        )
        (output / "figures").rename(stage / "figures")
        for path in output.glob("*.json"):
            path.rename(checks / path.name)
        save_json(
            checks / "manifest.json",
            dict(
                mode=mode,
                inputs=settings["sha256"],
                settings=settings["metadata"],
                outputs={
                    str(p.relative_to(stage)): checksum(p)
                    for p in sorted(stage.rglob("*"))
                    if p.is_file()
                },
            ),
        )
        require(
            not target.exists(), "Run folder collision. Retry with a new timestamp."
        )
        stage.rename(target)
        print(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Rebuild the AI trust reports into a new folder."
    )
    parser.add_argument(
        "mode", choices=["both", "r", "python"], nargs="?", default="both"
    )
    os.chdir(ROOT)
    run(parser.parse_args().mode)
