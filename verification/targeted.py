"""Rebuild the archived v1.2.0 targeted checks and their historical manuscript table."""

import argparse
import csv
import json
from collections import defaultdict
from math import erfc, isfinite, sqrt
from pathlib import Path

from exploratory import MODEL_KEY, REFERENCE, TABLES, check, close, compare, index

MIXED = ("tight_21", "tight_25", "alternate_25")
OUTCOMES = {
    "written_followup": "Submission",
    "category_occurrence": "Occurrence",
    "category_composition": "Composition",
}


def key(row):
    return tuple(row[k] for k in MODEL_KEY)


def by_family(pairs):
    groups = defaultdict(list)
    for row in pairs:
        groups[row["family"], row["outcome"]].append(row)
    return groups


def adjusted(rows, replacements):
    def raw(row):
        return replacements.get(key(row), row["refit_p"])

    ranked = sorted(rows, key=raw)
    best = 1.0
    result = {}
    driver = None
    for rank in range(len(ranked), 0, -1):
        row = ranked[rank - 1]
        candidate = raw(row) * len(rows) / rank
        if candidate <= best:
            best, driver = candidate, (row, rank)
        result[key(row)] = best
    check(driver is not None, "Invalid BH calculation")
    return result, driver


def manuscript_values(groups, report, summaries):
    for group in report["families"]:
        family, outcome = group["family"], group["outcome"]
        rows = groups[family, outcome]
        values, (driver, rank) = adjusted(rows, {})
        check(
            all(close(values[key(r)], r["refit_p_FDR"]) for r in rows),
            "BH check failed",
        )
        sensitivity = {
            r["method"]: r["sensitivity_min"]
            for r in summaries
            if (r["family"], r["outcome"]) == (family, outcome)
        }
        yield dict(
            family=family,
            outcome=outcome,
            tests=len(rows),
            historical_minimum=f"{group['printed_min']:.3f}",
            reconstruction_minimum=f"{group['author_min']:.3f}",
            reference_minimum=f"{min(values.values()):.3f}",
            targeted_21=sensitivity.get("tight_21", ""),
            targeted_25=sensitivity.get("tight_25", ""),
            action="retain"
            if group["matches_printed"]
            else "report both specifications",
            minimum_full_precision=min(values.values()),
            bh_rank=rank,
            moderator_at_rank=driver["moderator"],
            category_at_rank=driver["category"],
            raw_p_at_rank=driver["refit_p"],
            raw_below_05=group["raw_below_05"],
            adjusted_below_05=group["adjusted_below_05"],
        )


def checked_fits(directory, name, fields, targets):
    fits = index(directory / f"{name}_fits.csv", fields)
    check(
        fits.keys() == targets.keys(),
        "Missing or unexpected sensitivity fits in " + name,
    )
    for model, row in fits.items():
        pair = targets[model]
        check(
            all(row[f] == pair[f] for f in ("participants", "n", "converged")),
            f"Invalid fit or sample {model}",
        )
        b, se, p = (float(row[k]) for k in ("b", "SE", "p"))
        check(
            all(map(isfinite, [b, se, p]))
            and se > 0
            and close(p, erfc(abs(b / se) / sqrt(2))),
            f"Invalid test {model}",
        )
        if name != "intercept":
            sd, slope, corr, ll, hessian = (
                float(row[k])
                for k in (
                    "intercept_SD",
                    "slope_SD",
                    "random_corr",
                    "log_lik",
                    "min_hessian_eigenvalue",
                )
            )
            check(
                all(map(isfinite, [sd, slope, corr, ll, hessian]))
                and min(sd, slope) > 0
                and abs(corr) <= 1
                and (row["category"] != "disagree" or corr == 0),
                f"Invalid covariance {model}",
            )
            check(
                row["near_boundary"]
                == str(min(sd, slope) < 0.05 or abs(corr) > 0.995).upper(),
                f"Invalid boundary flag {model}",
            )
            check(
                row["method"].endswith(row["points"])
                and float(row["tolerance"]) == 1e-10,
                f"Incorrect settings {model}",
            )
    return fits


def evaluate(groups, flagged, directory):
    expected = {(*k, m): r for k, r in flagged.items() for m in MIXED}
    mixed = checked_fits(directory, "stability", (*MODEL_KEY, "method"), expected)
    simpler = checked_fits(
        directory,
        "intercept",
        MODEL_KEY,
        {k: r for k, r in flagged.items() if r["category"] == "disagree"},
    )
    independent = checked_fits(
        directory,
        "independent",
        MODEL_KEY,
        {k: r for k, r in flagged.items() if r["category"] == "divert"},
    )
    check(
        all(
            float(r["random_corr"]) == 0 and r["method"] == "independent_25"
            for r in independent.values()
        ),
        "Unexpected independent model",
    )
    additional = groups["UCLA_MAILS", "category_occurrence"]
    _, (driver, _) = adjusted(additional, {})
    target = key(driver)
    check(target not in flagged, "Rank check duplicates a flagged fit.")
    ranks = checked_fits(
        directory,
        "rank",
        (*MODEL_KEY, "method"),
        {(*target, "rank_" + points): driver for points in ("21", "25")},
    )
    details = []
    summaries = []
    scenarios = {
        method: {k[:-1]: v for k, v in mixed.items() if k[-1] == method}
        for method in MIXED
    }
    scenarios.update(intercept_25=simpler, independent_25=independent)
    for scenario, fits in scenarios.items():
        if scenario.startswith("tight_"):
            fits[target] = ranks[(*target, scenario.replace("tight_", "rank_"))]
        rejected = {
            model
            for model, fit in fits.items()
            if float(fit.get("min_hessian_eigenvalue", 1)) <= 0
        }
        check(
            not rejected or scenario == "alternate_25",
            "Unstable fit in a primary sensitivity scenario",
        )
        for (family, outcome), rows in groups.items():
            changed = [r for r in rows if key(r) in fits]
            if not changed:
                continue
            updates = {
                key(r): float(fits[key(r)]["p"])
                for r in changed
                if key(r) not in rejected
            }
            values, _ = adjusted(rows, updates)
            summaries.append(
                dict(
                    method=scenario,
                    family=family,
                    outcome=outcome,
                    tests=len(rows),
                    replaced=len(updates),
                    excluded=len(changed) - len(updates),
                    reference_min=min(r["refit_p_FDR"] for r in rows),
                    sensitivity_min=min(values.values()),
                    raw_changes=sum(
                        (updates[key(r)] < 0.05) != (r["refit_p"] < 0.05)
                        for r in changed
                        if key(r) not in rejected
                    ),
                    adjusted_changes=sum(
                        (values[key(r)] < 0.05) != (r["refit_p_FDR"] < 0.05)
                        for r in rows
                    ),
                    adjusted_below_05=sum(v < 0.05 for v in values.values()),
                )
            )
            for r in changed:
                model = key(r)
                fit = fits[model]
                b = float(fit["b"])
                details.append(
                    dict(zip(MODEL_KEY, model, strict=True))
                    | dict(
                        method=scenario,
                        b=b,
                        delta_b=b - r["refit_b"],
                        SE=float(fit["SE"]),
                        included=model not in rejected,
                        p=updates.get(model, ""),
                        q=values[model] if model not in rejected else "",
                        slope_SD=fit.get("slope_SD", ""),
                        random_corr=fit.get("random_corr", ""),
                        near_boundary=fit.get("near_boundary", ""),
                        log_lik=fit.get("log_lik", ""),
                        delta_log_lik_same_points=float(fit["log_lik"])
                        - r["refit_log_lik"]
                        if scenario == "tight_21"
                        else "",
                    )
                )
    return details, summaries


def generate(directory=TABLES):
    report, pairs = compare(REFERENCE / "v120")
    groups = by_family(pairs)
    flagged = {key(r): r for r in pairs if r["outside_tolerance"]}
    local = index(REFERENCE / "matched_environment.csv", MODEL_KEY)
    check(local.keys() == flagged.keys(), "Matched-environment models differ")
    for model, row in local.items():
        pair = flagged[model]
        check(
            all(row[k] == pair[k] for k in ("n", "participants", "converged"))
            and all(
                close(row[k], pair["refit_" + k])
                for k in (
                    "b",
                    "SE",
                    "log_lik",
                    "intercept_SD",
                    "slope_SD",
                    "random_corr",
                )
            ),
            f"Local implementations disagree for {model}",
        )

    def agreement(field):
        return sum(
            f"{r['author_' + field]:.3f}" == f"{r['refit_' + field]:.3f}" for r in pairs
        )

    details, summaries = evaluate(groups, flagged, directory)
    counts = dict(
        models=len(pairs),
        strict=len(pairs) - len(flagged),
        matched_local=len(local),
        rounded_matches={k: agreement(k) for k in ("b", "SE", "p", "p_FDR")},
        matching_raw=len(pairs) - report["raw_disagreements"],
        matching_adjusted=len(pairs) - report["adjusted_disagreements"],
        stability_tests=len(details),
        excluded_hessian=sum(not r["included"] for r in details),
        near_boundary=sum(r["near_boundary"] == "TRUE" for r in details),
        raw_changes=sum(r["raw_changes"] for r in summaries),
        adjusted_changes=sum(r["adjusted_changes"] for r in summaries),
    )
    counts["included"] = sum(r["included"] for r in details)
    counts["failed_starts"] = int(
        json.loads((REFERENCE / "correlated_start.json").read_text())["status"]
        == "failed"
    )
    return {
        "manuscript_values.csv": list(manuscript_values(groups, report, summaries)),
        "sensitivity_comparison.csv": details,
        "sensitivity_families.csv": summaries,
        "agreement.json": counts,
    }


def write_results(folder, outputs):
    folder.mkdir(parents=True, exist_ok=False)
    for name, rows in outputs.items():
        with (folder / name).open("x", encoding="utf-8", newline="") as stream:
            if name.endswith(".json"):
                json.dump(rows, stream, indent=2)
                stream.write("\n")
            else:
                writer = csv.DictWriter(
                    stream, fieldnames=list(rows[0]), lineterminator="\n"
                )
                writer.writeheader()
                writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "destination", type=Path, help="New directory for the generated tables"
    )
    parser.add_argument(
        "--fits",
        type=Path,
        default=TABLES,
        help="Folder with stability_fits.csv and intercept_fits.csv",
    )
    args = parser.parse_args()
    write_results(args.destination, generate(args.fits))
