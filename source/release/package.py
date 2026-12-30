"""Build a Git source snapshot and two offline archives from a verified release."""

import argparse
import hashlib
import json
from html import escape
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
DOCUMENTS = {
    "trust_r": (
        "Paper analysis · R",
        "Start here for the main results, including the category occurrence GLMMs.",
    ),
    "trust_python": (
        "Parallel analysis · Python",
        "Review the notebook, plots and population-average estimates.",
    ),
    "exploratory": (
        "Exploratory replication",
        "Review the 77 reference estimates, sensitivity analyses and suggested Results text.",
    ),
    "codebook": (
        "Data codebook",
        "Check the sample, trial fields, scoring rules and message categories.",
    ),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha_list(files):
    return "".join(
        f"{digest(value)}  {name}\n" for name, value in sorted(files.items())
    ).encode()


def report_files(version, run):
    if run:
        sys.path.insert(0, str(ROOT / "source/python"))
        from compare import compare_results
        from inputs import read_json

        manifest = read_json(run / "verification/manifest.json")
        if manifest["mode"] != "both" or not manifest["settings"]["reference"]:
            raise ValueError("Expected a paired reference run.")
        saved = read_json(ROOT / "verification/r.json")
        for edition in ("r", "python"):
            current = read_json(run / "verification" / (edition + ".json"))
            if current["settings"] != saved["settings"]:
                raise ValueError("Rebuild with the reference inputs and settings.")
            comparison = compare_results(saved, current)
            if comparison["adjusted_disagreements"]:
                raise ValueError("Run decisions do not match the reference release.")
            if edition == "r" and not (
                len(current["reference_checks"]) == 124
                and all(row["passed"] for row in current["reference_checks"])
            ):
                raise ValueError("Incomplete R reference checks.")
        report = compare_results(
            read_json(run / "verification/r.json"),
            read_json(run / "verification/python.json"),
        )
        if report["adjusted_disagreements"]:
            raise ValueError("Inspect the new interaction results before publishing.")

    blocks = []
    files = {}
    for stem, (title, details) in DOCUMENTS.items():
        links = []
        for suffix in ("html", "pdf"):
            name = f"{stem}.{suffix}"
            path = ROOT / ("materials" if stem == "codebook" else "reports") / name
            if run and stem.startswith("trust_"):
                path = run / "reports" / name
                if digest(path.read_bytes()) != manifest["outputs"]["reports/" + name]:
                    raise ValueError(f"Report changed since the paired run: {name}")
            if not path.exists() and stem == "codebook":
                path = ROOT / "reports" / name
            files[name] = path.read_bytes()
            if suffix == "html" and version.encode() not in files[name]:
                raise ValueError(f"Report does not identify version {version}: {name}")
            links.append(
                f'<a href="{name}" aria-label="{escape(title)} {suffix.upper()}">{suffix.upper()}</a>'
            )
        blocks.append(
            f'<article><div><h2>{escape(title)}</h2><p>{escape(details)}</p></div><nav aria-label="{escape(title)}">{"".join(links)}</nav></article>'
        )
    template = Path(__file__).with_name("index.html.in").read_text(encoding="utf-8")
    files["index.html"] = (
        template.replace("{documents}", "\n".join(blocks))
        .replace("{version}", version)
        .replace(
            "{doi}",
            escape(
                json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))["doi"]
            ),
        )
        .encode()
    )
    files["license"] = (ROOT / "license").read_bytes()
    files["license-data.md"] = (ROOT / "license-data.md").read_bytes()
    files["CITATION.cff"] = (ROOT / "CITATION.cff").read_bytes()
    files["sha256.txt"] = sha_list(files)
    return files


def collect_source():
    manifest = "verification/manifest.json"
    expected = json.loads((ROOT / manifest).read_text(encoding="utf-8"))
    files = {}
    for name in sorted([*expected, manifest]):
        path = ROOT / name
        if not path.resolve().is_relative_to(ROOT) or path.suffix in {
            ".pdf",
            ".html",
            ".zip",
        }:
            raise ValueError(f"Unexpected source path {name}")
        files[name] = path.read_bytes()
        if name != manifest and digest(files[name]) != expected[name]:
            raise ValueError(f"Changed release file {name}")
    return files


def write_zip(path, folder, files):
    with ZipFile(path, "x") as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(f"{folder}/{name}")
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(path) as archive:
        if len(archive.namelist()) != len(files) or archive.testzip():
            raise ValueError(f"Invalid release archive {path.name}")


def package(destination, run):
    if destination.exists():
        raise FileExistsError(
            f"Destination already exists. Choose a new folder: {destination}"
        )
    subprocess.run([sys.executable, str(ROOT / "verification/verify.py")], check=True)
    version = tomllib.loads((ROOT / "environment/pyproject.toml").read_text())[
        "project"
    ]["version"]
    source = collect_source()
    reports = report_files(version, run)
    full = {**source, **{f"reports/{name}": data for name, data in reports.items()}}
    full["sha256.txt"] = sha_list(full)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as stage:
        bundle = Path(stage) / "release"
        bundle.mkdir()
        for label, files in (("source", source), ("reports", reports), ("full", full)):
            stem = f"ai_trust_{label}_v{version}"
            write_zip(bundle / (stem + ".zip"), stem, files)
        (bundle / "codebook.pdf").write_bytes(reports["codebook.pdf"])
        downloads = {path.name: path.read_bytes() for path in bundle.iterdir()}
        (bundle / "sha256.txt").write_bytes(sha_list(downloads))
        bundle.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "destination", type=Path, help="New folder for the release archives"
    )
    parser.add_argument("--run", type=Path, help="Reference paired run directory")
    args = parser.parse_args()
    package(args.destination, args.run)
