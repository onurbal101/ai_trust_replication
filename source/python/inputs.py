import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
import re
import csv
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), f"Duplicate field in {path}")
        return dict(pairs)

    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def checksum(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_inputs(directory, config):
    require(
        set(config)
        == {
            "files",
            "sha256",
            "failed_checks_to_exclude",
            "exclude_ids",
        },
        "Check settings.json keys against readme.md",
    )
    threshold = config["failed_checks_to_exclude"]
    require(
        type(threshold) is int and 1 <= threshold <= 4,
        "Set failed_checks_to_exclude to an integer from 1 to 4",
    )
    ids = config["exclude_ids"]
    require(
        isinstance(ids, list)
        and all(isinstance(i, str) and i.strip() for i in ids)
        and len(ids) == len(set(ids)),
        "exclude_ids must be an array of unique nonempty strings",
    )
    roles = {"people", "coding"}
    require(
        set(config["files"]) == set(config["sha256"]) == roles,
        "Specify a filename and SHA-256 for each input role",
    )
    paths = {}
    for role, filename in config["files"].items():
        require(
            isinstance(filename, str) and Path(filename).name == filename,
            f"Use a plain file name for {role} and set TRUST_DATA for its directory",
        )
        path = directory / filename
        require(
            path.is_file(),
            f"Missing {role} input {path}. Check TRUST_DATA and settings.json",
        )
        require(
            checksum(path) == config["sha256"][role],
            f"SHA-256 mismatch for {role}. Check the file version before updating settings.json",
        )
        paths[role] = path
    require(
        len(set(p.resolve() for p in paths.values())) == len(paths),
        "Two input roles point to the same file",
    )
    return paths


def configuration():
    config_path = Path(os.getenv("TRUST_SETTINGS", "settings.json"))
    config = read_json(config_path)
    paths = verify_inputs(Path(os.getenv("TRUST_DATA", "input")), config)
    design = read_json("input/design.json")
    hashes = {
        name: checksum(path)
        for name, path in {
            "settings.json": config_path,
            "design.json": "input/design.json",
            "scales.json": "input/scales.json",
        }.items()
    }
    metadata = {
        "config_sha256": hashes["settings.json"],
        "design_sha256": hashes["design.json"],
        "scales_sha256": hashes["scales.json"],
        "include_coding": True,
        "failed_checks_to_exclude": config["failed_checks_to_exclude"],
        "extra_exclusions": len(config["exclude_ids"]),
        "reference": hashes == read_json("verification/reference-settings.json"),
    }
    topics = design["topics"]
    require(
        len(topics)
        == len(set(topics))
        == len(set(design["topic_labels"]))
        == len(design["topic_labels"])
        and len(topics) % 2 == 0,
        "Expected distinct paired topic IDs and topic labels",
    )
    families = [
        name
        for family in design["families"].values()
        for name in ([family] if isinstance(family, str) else family)
    ]
    require(
        sorted(families) == sorted(design["moderators"]),
        "Every moderator must belong to exactly one test family",
    )
    return dict(config, **design, include_coding=True, paths=paths, metadata=metadata)


def output_directory():
    return Path(os.environ.get("TRUST_RESULTS", f"output/runs/{run_stamp()}"))


def run_stamp():
    stamp = os.environ.get(
        "TRUST_STAMP", datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    )
    require(re.fullmatch(r"[0-9]{8}_[0-9]{6}_[0-9]{6}", stamp), "Invalid UTC run stamp")
    return stamp


def publish(files, destination, stamp, *, root=None):
    destination.mkdir(parents=True, exist_ok=True)
    targets = {}
    for source in files:
        path = destination / (source.relative_to(root) if root else source.name)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            path = path.with_name(f"{path.stem}_{stamp}{path.suffix}")
        require(
            not path.exists(), f"Output collision at {path}. Retry with a new stamp."
        )
        targets[source] = path
    for source, target in targets.items():
        os.link(source, target)
    return list(targets.values())


def save_json(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as stage:
        source = Path(stage) / path.name
        source.write_text(
            json.dumps(record, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
        return publish([source], path.parent, run_stamp())[0]


def export_results(record, figures=None):
    output = output_directory()
    output.mkdir(parents=True, exist_ok=True)
    tables = {
        name: rows
        for name, rows in record.items()
        if name not in {"settings", "followups"}
    }
    for key, rows in (record["followups"] or {}).items():
        tables[f"followup_{key}"] = rows
    with tempfile.TemporaryDirectory(dir=output) as directory:
        stage = Path(directory)
        for key, rows in tables.items():
            with (stage / f"python_{key}.csv").open(
                "w", newline="", encoding="utf-8"
            ) as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        (stage / "python.json").write_text(
            json.dumps(record, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
        if figures:
            (stage / "figures").mkdir()
            for name, svg in figures.items():
                require(re.fullmatch(r"[a-z0-9_]+", name), "Invalid figure name")
                require(svg and b"<svg" in svg, f"Missing or invalid SVG for {name}")
                (stage / "figures" / f"python_{name}.svg").write_bytes(svg)
        files = sorted(path for path in stage.rglob("*") if path.is_file())
        return publish(files, output, run_stamp(), root=stage)
