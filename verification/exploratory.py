"""Compare independent R fits against the supplied exploratory reconstruction."""

import argparse
import csv
import json
from collections import defaultdict
from math import erfc, isclose, isfinite, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "verification"
TABLES = ROOT / "output/reference/tables"
MODEL_KEY = ("family", "moderator", "outcome", "category")
TERMS = ("b", "SE", "z", "p", "p_FDR")
DIAGNOSTICS = ("intercept_SD", "slope_SD", "random_corr", "log_lik")
LIMITS = {field: 1e-6 for field in TERMS + DIAGNOSTICS}
LIMITS["log_lik"] = 1e-5


def check(valid, message):
    if not valid:
        raise ValueError(message)


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def index(path, fields):
    result = {}
    for row in rows(path):
        key = tuple("" if row[k] == "NA" else row[k] for k in fields)
        check(key not in result, f"Duplicate key in {path.name}: {key}")
        result[key] = row
    check(result, f"Empty file: {path.name}")
    return result


def close(a, b):
    return isclose(float(a), float(b), rel_tol=1e-11, abs_tol=1e-12)


def check_model(row, key):
    check(row["converged"] == "TRUE" and not row.get("error"), f"Failed fit: {key}")
    check(0 < int(row["participants"]) <= int(row["n"]), f"Invalid counts: {key}")
    check(all(isfinite(float(row[k])) for k in TERMS), f"Non-finite estimate: {key}")
    check(float(row["SE"]) > 0, f"Invalid standard error: {key}")
    z = float(row["b"]) / float(row["SE"])
    check(
        close(row["z"], z) and close(row["p"], erfc(abs(z) / sqrt(2))),
        f"Invalid Wald test: {key}",
    )
    if row["outcome"] == "category_composition":
        check(
            all(row[k] in ("NA", "") for k in (*DIAGNOSTICS, "near_boundary")),
            f"Unexpected GEE diagnostics: {key}",
        )
        return
    intercept, slope, correlation, likelihood = (float(row[k]) for k in DIAGNOSTICS)
    check(
        intercept > 0 and slope > 0 and abs(correlation) <= 1 and isfinite(likelihood),
        f"Invalid covariance or likelihood: {key}",
    )
    if row["category"] == "disagree":
        check(correlation == 0, f"Disagree requires independent random effects: {key}")
    near = min(intercept, slope) < 0.05 or abs(correlation) > 0.995
    check(row["near_boundary"] == str(near).upper(), f"Boundary flag mismatch: {key}")


def check_adjustment(group):
    ordered = sorted(group, key=lambda r: float(r["p"]))
    adjusted = 1.0
    for rank in range(len(group), 0, -1):
        row = ordered[rank - 1]
        adjusted = min(adjusted, float(row["p"]) * len(group) / rank)
        check(
            close(row["p_FDR"], adjusted),
            f"Incorrect BH adjustment for {row['moderator']} / {row['outcome']}",
        )
    return adjusted, float(ordered[-1]["p_FDR"])


def compare_model(key, author, refit):
    for row in (author, refit):
        check_model(row, key)
    comparison = dict(zip(MODEL_KEY, key, strict=True))
    for field in ("n", "participants", "converged"):
        left, right = [
            "" if row[field] == "NA" else row[field] for row in (author, refit)
        ]
        check(left == right, f"{key}: different {field} values ({left}, {right})")
        comparison[field] = right
    comparison["near_boundary"] = (
        "" if refit["near_boundary"] == "NA" else refit["near_boundary"]
    )
    outside = []
    for field, tolerance in LIMITS.items():
        values = [
            None if row[field] in ("", "NA") else float(row[field])
            for row in (author, refit)
        ]
        left, right = values
        diff = None if left is None else right - left
        comparison["author_" + field] = left
        comparison["refit_" + field] = right
        comparison["delta_" + field] = diff
        if diff is not None and abs(diff) > tolerance:
            outside.append(field)
    for field in ("p", "p_FDR"):
        comparison[field + "_decision_agrees"] = (float(author[field]) < 0.05) == (
            float(refit[field]) < 0.05
        )
    comparison["outside_tolerance"] = " ".join(outside)
    return comparison


def compare(directory):
    original = index(REFERENCE / "reconstructed_interactions.csv", MODEL_KEY)
    fitted = index(directory / "exploratory_interactions.csv", MODEL_KEY)
    reported = index(REFERENCE / "manuscript_comparison.csv", ("family", "outcome"))
    check(
        original.keys() == fitted.keys() and len(fitted) == 77,
        "Expected exactly the 77 supplied model keys.",
    )
    groups = defaultdict(list)
    comparisons = []
    for key, row in original.items():
        groups[key[0], key[2]].append(key)
        comparisons.append(compare_model(key, row, fitted[key]))
    check(
        groups.keys() == reported.keys() and len(groups) == 6,
        "Incorrect exploratory families.",
    )
    summaries = []
    for group, keys in groups.items():
        reference = reported[group]
        check(len(keys) == int(reference["n_tests"]), f"Wrong test count in {group}")
        author_min, author_max = check_adjustment([original[k] for k in keys])
        new_min, new_max = check_adjustment([fitted[k] for k in keys])
        check(
            close(author_min, reference["minimum_p_FDR"])
            and close(author_max, reference["maximum_p_FDR"]),
            f"Inconsistent supplied range in {group}",
        )
        printed = float(reference["printed_minimum"])

        def matches(low, high):
            if (
                group == ("UCLA_MAILS", "written_followup")
                and abs(high - printed) >= 0.0005
            ):
                return False
            return abs(low - printed) < 0.0005

        check(
            matches(author_min, author_max)
            == (reference["matches_printed_rounding"] == "TRUE"),
            "Inconsistent manuscript flag",
        )
        summaries.append(
            dict(
                family=group[0],
                outcome=group[1],
                tests=len(keys),
                author_min=author_min,
                refit_min=new_min,
                printed_min=printed,
                matches_printed=matches(new_min, new_max),
                author_max=author_max,
                refit_max=new_max,
                raw_below_05=sum(float(fitted[k]["p"]) < 0.05 for k in keys),
                adjusted_below_05=sum(float(fitted[k]["p_FDR"]) < 0.05 for k in keys),
            )
        )
    report = dict(
        models=len(fitted),
        converged=sum(x["converged"] == "TRUE" for x in fitted.values()),
        near_boundary=sum(x["near_boundary"] == "TRUE" for x in fitted.values()),
        matching_samples=len(fitted),
        absolute_tolerances=LIMITS,
        maximum_absolute_difference={
            k: max(
                abs(c["delta_" + k]) for c in comparisons if c["delta_" + k] is not None
            )
            for k in LIMITS
        },
        outside_coefficient_tolerance=sum(
            abs(r["delta_b"]) > LIMITS["b"] for r in comparisons
        ),
        outside_adjusted_p_tolerance=sum(
            abs(r["delta_p_FDR"]) > LIMITS["p_FDR"] for r in comparisons
        ),
        matching_coefficient_signs=sum(
            (r["author_b"] > 0) == (r["refit_b"] > 0) for r in comparisons
        ),
        outside_tolerance=sum(bool(r["outside_tolerance"]) for r in comparisons),
        raw_disagreements=sum(not r["p_decision_agrees"] for r in comparisons),
        adjusted_disagreements=sum(not r["p_FDR_decision_agrees"] for r in comparisons),
        families=summaries,
    )
    return report, comparisons


def save(directory, report, comparisons):
    directory.mkdir(parents=True, exist_ok=False)
    files = {
        "exploratory_comparison.csv": comparisons,
        "exploratory_families_comparison.csv": report["families"],
    }
    for name, records in files.items():
        with (directory / name).open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=list(records[0]), lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(records)
    with (directory / "exploratory_comparison.json").open(
        "x", encoding="utf-8"
    ) as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory",
        nargs="?",
        type=Path,
        default=TABLES,
        help="Folder with exploratory_interactions.csv from a reference-data fit",
    )
    parser.add_argument(
        "--save", type=Path, help="New directory for the comparison files"
    )
    args = parser.parse_args()
    report, comparisons = compare(args.directory)
    if args.save:
        save(args.save, report, comparisons)
    print(json.dumps(report, indent=2))
    if (
        report["outside_tolerance"]
        or report["adjusted_disagreements"]
        or report["raw_disagreements"]
    ):
        raise SystemExit("Review flagged rows in the model comparison.")
