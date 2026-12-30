"""Check the full refits independently and export one row per interaction."""

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEYS = ("family", "moderator", "outcome", "category")
SCENARIOS = ("tight_21", "tight_25", "simpler_25")
STATS = ("b", "SE", "p", "q")


def require(valid, message):
    if not valid:
        raise ValueError(message)


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def key(row):
    return tuple(row[name] for name in KEYS)


def indexed(rows, fields=KEYS):
    mapping = {tuple(row[name] for name in fields): row for row in rows}
    require(len(mapping) == len(rows), f"Duplicate key for {fields}")
    return mapping


def check_value(actual, expected, label):
    require(
        math.isclose(float(actual), float(expected), rel_tol=1e-11, abs_tol=1e-12),
        f"{label} differs: {actual} vs {expected}",
    )


def bh(rows):
    ordered = sorted(rows, key=lambda row: float(row["p"]))
    ceiling = 1.0
    for rank in range(len(rows), 0, -1):
        row = ordered[rank - 1]
        ceiling = min(ceiling, float(row["p"]) * len(rows) / rank)
        check_value(row["q"], ceiling, f"BH for {key(row)}")
    return ceiling


def validate_jobs(tables, reference):
    attempts = defaultdict(list)
    expected = set()
    for identity, row in reference.items():
        orders = ("0",) if row["outcome"] == "category_composition" else ("21", "25")
        expected.update((identity, order) for order in orders)
    for row in tables["attempts"]:
        attempts[key(row), row["integration"]].append(row)
    require(set(attempts) == expected and len(expected) == 119, "Wrong set of refits")
    selected = {}
    for job, records in attempts.items():
        for number, row in enumerate(records, start=1):
            passed = number == len(records)
            require(
                int(row["attempt"]) == number
                and row["accepted"] == str(passed).upper()
                and bool(row["reason"]) != passed,
                f"Invalid attempt sequence for {job}",
            )
        row = records[-1]
        require(
            row["converged"] == "TRUE" and float(row["tolerance"]) == 1e-10,
            f"Invalid fit for {job}",
        )
        if job[1] != "0":
            require(
                float(row["min_hessian_eigenvalue"]) > 0 and row["points"] == job[1],
                f"Inspect {job}",
            )
            flag = (
                min(float(row[s]) for s in ("intercept_SD", "slope_SD")) < 0.05
                or abs(float(row["random_corr"])) > 0.995
            )
            require(
                row["near_boundary"] == str(flag).upper(),
                f"Wrong boundary flag for {job}",
            )
            if job[1] == "21":
                require(
                    float(row["log_lik"])
                    >= float(reference[job[0]]["refit_log_lik"]) - 1e-5,
                    f"Lower likelihood for {job}",
                )
        selected[job] = row
    reduced = indexed(tables["reduced"])
    require(
        set(reduced)
        == {
            k
            for k in reference
            if k[2] == "category_occurrence" and k[3] in {"divert", "disagree"}
        },
        "Wrong reduced models",
    )
    for identity, row in reduced.items():
        require(
            row["points"] == "25" and row["converged"] == "TRUE",
            f"Invalid simpler fit for {identity}",
        )
        if identity[3] == "divert":
            require(
                row["method"] == "independent"
                and float(row["random_corr"]) == 0
                and float(row["min_hessian_eigenvalue"]) > 0,
                f"Inspect independent slope fit for {identity}",
            )
        else:
            require(row["method"] == "intercept", f"Wrong reduced model for {identity}")
    return selected, reduced


def load_tables(folder):
    payload = (
        HERE / "exploratory.json"
        if folder.resolve() == (HERE.parent / "output/reference/tables").resolve()
        else folder / "exploratory.json"
    )
    data = json.loads(payload.read_text(encoding="utf-8"))
    require(
        data["settings"]["reference"] is True, "Test data cannot be used in a report."
    )
    tables = {}
    for name in (
        "models",
        "scenarios",
        "reduced",
        "attempts",
        "interactions",
        "families",
    ):
        rows = read(folder / f"exploratory_{name}.csv")
        require(len(rows) == len(data[name]), f"Wrong count for {name}")
        for row, saved in zip(rows, data[name], strict=True):
            require(row.keys() == saved.keys(), f"JSON columns differ in {name}")
            for field, value in row.items():
                other = saved[field]
                if isinstance(other, bool) or other is None or isinstance(other, str):
                    expected = (
                        ""
                        if other is None
                        else str(other).upper()
                        if isinstance(other, bool)
                        else other
                    )
                    require(value == expected, f"JSON mismatch in {name} / {field}")
                else:
                    check_value(value, other, f"JSON {name} / {field}")
        tables[name] = rows
    return tables


def validate(folder):
    reference = indexed(read(HERE / "v120" / "exploratory_comparison.csv"))
    manuscript = indexed(
        read(HERE / "manuscript_comparison.csv"), ("family", "outcome")
    )
    tables = load_tables(folder)
    require(
        len(reference) == 77 and len(tables["models"]) == 231,
        "Expected three complete sets of 77",
    )
    families = indexed(tables["scenarios"], ("scenario", "family", "outcome"))
    require(len(families) == 18, "Expected six families per scenario")
    selected, reduced = validate_jobs(tables, reference)
    primary = indexed(tables["interactions"])
    require(primary.keys() == reference.keys(), "Incorrect primary model set.")
    result = {}
    for identity, ref in reference.items():
        result[identity] = {name: ref[name] for name in (*KEYS, "n", "participants")}
        for prefix, tag in (("author", "author"), ("refit", "v120")):
            for field in STATS:
                result[identity][f"{tag}_{field}"] = ref[
                    f"{prefix}_{'p_FDR' if field == 'q' else field}"
                ]
    for scenario in SCENARIOS:
        rows = indexed([r for r in tables["models"] if r["scenario"] == scenario])
        require(rows.keys() == reference.keys(), f"Wrong model keys for {scenario}")
        groups = defaultdict(list)
        for identity, row in rows.items():
            order = "0" if row["outcome"] == "category_composition" else scenario[-2:]
            fit = selected[identity, order]
            if scenario == "simpler_25":
                fit = reduced.get(identity, fit)
            for field in (
                "b",
                "SE",
                "p",
                "method",
                "n",
                "participants",
                "near_boundary",
            ):
                require(
                    row[field] == fit[field],
                    f"Mismatch for {identity} / {scenario} / {field}",
                )
            for field in ("n", "participants"):
                require(
                    row[field] == reference[identity][field],
                    f"Sample changed for {identity}",
                )
            require(
                row["converged"] == "TRUE" and float(row["SE"]) > 0,
                f"Invalid estimate for {identity}",
            )
            z = float(row["b"]) / float(row["SE"])
            check_value(row["z"], z, f"z for {identity}")
            check_value(
                row["p"], math.erfc(abs(z) / math.sqrt(2)), f"Wald test for {identity}"
            )
            if scenario == "tight_21":
                for field in ("b", "SE", "z", "p", "q", "n", "participants"):
                    check_value(
                        row[field],
                        primary[identity]["p_FDR" if field == "q" else field],
                        f"Primary {field} for {identity}",
                    )
                for field in (
                    "intercept_SD",
                    "slope_SD",
                    "random_corr",
                    "log_lik",
                    "near_boundary",
                ):
                    require(
                        primary[identity][field] == row[field],
                        f"Primary diagnostics differ for {identity}",
                    )
            for field in STATS:
                check_value(
                    row[f"old_{field}"],
                    result[identity][f"v120_{field}"],
                    f"baseline {field} for {identity}",
                )
                result[identity][f"{scenario}_{field}"] = row[field]
            result[identity][f"{scenario}_boundary"] = row["near_boundary"]
            groups[row["family"], row["outcome"]].append(row)
        require(groups.keys() == manuscript.keys(), "Unexpected testing families")
        for group, members in groups.items():
            minimum = bh(members)
            saved = families[scenario, *group]
            paper = manuscript[group]
            check_value(
                saved["v120_min"],
                min(float(r["old_q"]) for r in members),
                f"Baseline minimum {group}",
            )
            require(
                int(saved["near_boundaries"])
                == sum(r["near_boundary"] == "TRUE" for r in members),
                f"Boundary count {group}",
            )
            require(
                len(members) == int(saved["tests"]) == int(paper["n_tests"]),
                f"Wrong count in {group}",
            )
            check_value(saved["minimum_q"], minimum, f"Minimum for {group}")
            check_value(
                saved["printed_minimum"],
                paper["printed_minimum"],
                f"Printed value for {group}",
            )
            require(
                saved["matches_printed"]
                == str(abs(minimum - float(paper["printed_minimum"])) < 0.0005).upper(),
                f"Incorrect rounding comparison for {group}",
            )
            for field, label in (("p", "raw"), ("q", "adjusted")):
                hits = sum(float(r[field]) < 0.05 for r in members)
                changes = sum(
                    (float(r[field]) < 0.05) != (float(r[f"old_{field}"]) < 0.05)
                    for r in members
                )
                require(
                    hits == int(saved[f"{label}_below_05"])
                    and changes == int(saved[f"{label}_changes"]),
                    f"Wrong decisions in {group}",
                )
        print(
            scenario,
            "verified",
            len(rows),
            "interactions and",
            len(groups),
            "BH families",
        )
    return list(result.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--export", type=Path)
    args = parser.parse_args()
    rows = validate(args.folder)
    if args.export:
        with args.export.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
