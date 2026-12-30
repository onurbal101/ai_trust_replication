"""Check the reference release with Python 3.11 or later, without fitting models."""

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from targeted import generate as historical_tables, write_results
from publication import generate
from data_quality import check_data
from exploratory import MODEL_KEY, TABLES, close, compare, index, save

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "source/python"))
from frequencies import read_rows, trial_rows  # noqa: E402
from inputs import checksum, configuration, read_json, require  # noqa: E402


def check_reconstruction():
    report, pairs = compare(TABLES)
    designs = index(Path("verification/exploratory_input_check.csv"), MODEL_KEY)
    require(len(designs) == len(pairs), "Incomplete model input checks.")
    for pair in pairs:
        key = tuple(pair[name] for name in MODEL_KEY)
        group = designs[key]
        require(
            group["rows"] == pair["n"]
            and group["people"] == pair["participants"]
            and float(group["max_trait_delta"]) == float(group["max_use_delta"]) == 0,
            f"Model inputs differ for {key}",
        )
    with TemporaryDirectory() as temporary:
        folder = Path(temporary) / "audit"
        save(folder, report, pairs)
        for path in folder.iterdir():
            reference = Path("verification") / path.name
            if path.suffix == ".json":
                equal = read_json(reference) == read_json(path)
            else:
                equal = list(read_rows(reference)) == list(read_rows(path))
            require(equal, f"Recalculation differs from {reference}.")
    families = index(TABLES / "exploratory_families.csv", ("family", "outcome"))
    require(len(families) == len(report["families"]), "Missing or duplicate BH family.")
    for group in report["families"]:
        row = families[group["family"], group["outcome"]]
        require(
            int(row["n_tests"]) == group["tests"]
            and close(row["minimum_p_FDR"], group["refit_min"])
            and close(row["maximum_p_FDR"], group["refit_max"])
            and int(row["raw_below_05"]) == group["raw_below_05"]
            and int(row["adjusted_below_05"]) == group["adjusted_below_05"],
            "Family summary is inconsistent with the refit table.",
        )
    check_records("exploratory", ("interactions", "families"))
    print("Comparison against the authors’ reconstruction under earlier settings")
    mismatch = sum(not family["matches_printed"] for family in report["families"])
    print(
        f"Checked {len(pairs)} exploratory refits. {report['outside_tolerance']} outside tolerance."
    )
    print(
        f"{mismatch} of {len(report['families'])} minima differ from manuscript rounding."
    )
    require(
        not report["adjusted_disagreements"] and not report["raw_disagreements"],
        "Exploratory decisions differ. Inspect the comparison table.",
    )


def check_records(prefix, names):
    payload = read_json(f"verification/{prefix}.json")
    require(
        payload["settings"] == configuration()["metadata"],
        "Wrong exploratory settings.",
    )
    for name in names:
        observed = list(read_rows(TABLES / f"{prefix}_{name}.csv"))
        require(len(payload[name]) == len(observed), "Model JSON row count differs.")
        for row, record in zip(observed, payload[name], strict=True):
            require(row.keys() == record.keys(), "Model JSON columns differ.")
            for key, value in record.items():
                if value is None:
                    valid = row[key] == ""
                elif isinstance(value, bool):
                    valid = row[key] == str(value).upper()
                elif isinstance(value, (int, float)):
                    valid = close(row[key], value)
                else:
                    valid = row[key] == value
                require(valid, f"Model CSV and JSON differ at {key}.")


def check_publication():
    for name in ("stability", "rank", "intercept", "independent"):
        check_records(name, ("fits",))
    with TemporaryDirectory() as tmp:
        folder = Path(tmp) / "publication"
        outputs = historical_tables()
        write_results(folder, outputs)
        for path in folder.iterdir():
            saved = Path("verification/v120") / path.name
            require(
                saved.read_bytes() == path.read_bytes(),
                f"Regenerated values differ from {saved}",
            )
        audit = outputs["agreement.json"]
        print(
            f"{audit['matched_local']} local author checks. {audit['included']} usable sensitivity fits. "
            f"{audit['excluded_hessian']} invalid curvature. {audit['failed_starts']} failed start."
        )
        print(
            f"Changed decisions across sensitivity checks: {audit['raw_changes']} raw, {audit['adjusted_changes']} adjusted."
        )


def check_complete_run():
    from full_report import report_text

    require(
        report_text(TABLES)
        == Path("verification/exploratory.md").read_text(encoding="utf-8"),
        "Exploratory report does not match the saved estimates.",
    )
    with TemporaryDirectory() as tmp:
        folder = Path(tmp) / "new"
        tables = generate()
        write_results(folder, tables)
        for path in folder.iterdir():
            location = Path("verification") if path.suffix == ".json" else TABLES
            require(
                (location / path.name).read_bytes() == path.read_bytes(),
                f"Stale publication file {path.name}",
            )
        record = tables["agreement.json"]
        require(
            record["reference"] == "tight_21" and record["manuscript_matches"] == 6,
            "Review manuscript values",
        )
        for scenario, result in record["scenarios"].items():
            require(
                result["tests"] == 77
                and result["raw_below_05"] == 8
                and result["adjusted_below_05"]
                == result["q_changes_vs_reference"]
                == result["p_changes_vs_reference"]
                == 0,
                f"Review decisions for {scenario}",
            )
        require(
            record["scenarios"]["tight_21"]["near_boundaries"] == 12,
            "Review boundary count.",
        )
        print(
            "All six manuscript minima match at three decimals. All sensitivity decisions agree."
        )


def check_tables():
    settings = configuration()
    require(
        settings["metadata"]["reference"],
        "Unset TRUST_SETTINGS and TRUST_DATA for verification.",
    )
    folder = Path("output/reference/tables")
    observed = list(read_rows(folder / "trial_category_frequencies.csv"))
    rebuilt = [{k: str(v) for k, v in row.items()} for row in trial_rows(settings)]
    require(
        rebuilt == observed and len(observed) == 2520,
        "Trial table does not match study inputs.",
    )
    reference = list(read_rows(folder / "r_reference_checks.csv"))
    require(
        len(reference) == 124
        and all(
            row["passed"] == "TRUE"
            and abs(float(row["actual"]) - float(row["expected"]))
            <= float(row["tolerance"])
            for row in reference
        ),
        "R reference check failed.",
    )
    records = [
        read_json(Path("verification") / (name + ".json")) for name in ("r", "python")
    ]
    require(
        all(r["settings"] == settings["metadata"] for r in records),
        "Reference configuration differs.",
    )

    def decisions(key, record):
        return {row["model"]: row[key] < 0.05 for row in record["interactions"]}

    report = read_json("verification/comparison.json")
    for field, name in (("p", "raw"), ("q", "adjusted")):
        left, right = [decisions(field, r) for r in records]
        require(left.keys() == right.keys(), "Interaction models differ.")
        differences = sorted(k for k in left if left[k] != right[k])
        require(
            differences == sorted(report[name + "_disagreements"]),
            "Inconsistent comparison summary.",
        )
        print(f"{len(left)} {name} interaction decisions. Differences: {differences}")
    print(
        f"Rebuilt {len(rebuilt)} trials and verified {len(reference)} saved R checks."
    )


def main():
    os.chdir(ROOT)
    manifest = read_json("verification/manifest.json")
    for name, expected in manifest.items():
        path = Path(name)
        require(
            path.is_file() and checksum(path) == expected,
            f"Missing or modified file: {name}",
        )
    print(f"Verified SHA-256 for {len(manifest)} files.")
    sums = Path("sha256.txt")
    if sums.is_file():
        for line in sums.read_text(encoding="utf-8").splitlines():
            expected, name = line.split("  ", 1)
            path = Path(name)
            require(
                path.resolve().is_relative_to(ROOT)
                and path.is_file()
                and checksum(path) == expected,
                f"Missing or modified archive file: {name}",
            )
        print("Verified complete archive, including all rendered reports.")
    check_tables()
    check_data()
    check_reconstruction()
    print("Version 1.2.0 targeted checks")
    check_publication()
    print("Version 1.3.0 reference and sensitivity analyses")
    check_complete_run()


if __name__ == "__main__":
    main()
