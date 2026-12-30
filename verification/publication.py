"""Build version 1.3 manuscript values and comparisons from the complete R run."""

import argparse
from pathlib import Path

from exploratory import TABLES, compare, index, close, check
from targeted import adjusted, by_family, write_results
from validate_full import validate


def generate(directory=TABLES):
    rows = validate(directory)
    report, pairs = compare(directory)
    families = by_family(pairs)
    scenarios = index(
        directory / "exploratory_scenarios.csv", ("scenario", "family", "outcome")
    )
    manuscript = []
    for group in report["families"]:
        family, outcome = group["family"], group["outcome"]
        primary, higher, simpler = [
            scenarios[scenario, family, outcome]
            for scenario in ("tight_21", "tight_25", "simpler_25")
        ]
        values, (driver, rank) = adjusted(families[family, outcome], {})
        minimum = min(values.values())
        check(
            close(minimum, primary["minimum_q"]),
            "Primary minimum differs from sensitivity table",
        )
        manuscript.append(
            dict(
                family=family,
                outcome=outcome,
                tests=group["tests"],
                historical_minimum=f"{group['printed_min']:.3f}",
                reconstruction_minimum=f"{group['author_min']:.3f}",
                v120_minimum=f"{float(primary['v120_min']):.3f}",
                reference_minimum=f"{minimum:.3f}",
                minimum_full_precision=minimum,
                tight_25=float(higher["minimum_q"]),
                simpler_25=float(simpler["minimum_q"]),
                matches_printed=group["matches_printed"],
                bh_rank=rank,
                moderator_at_rank=driver["moderator"],
                category_at_rank=driver["category"],
                raw_p_at_rank=driver["refit_p"],
                raw_below_05=group["raw_below_05"],
                adjusted_below_05=group["adjusted_below_05"],
            )
        )
    agreement = dict(
        reference="tight_21",
        models=len(rows),
        manuscript_matches=sum(row["matches_printed"] for row in manuscript),
        author_comparison={
            field: report[field]
            for field in (
                "matching_samples",
                "matching_coefficient_signs",
                "outside_tolerance",
                "raw_disagreements",
                "adjusted_disagreements",
            )
        },
        scenarios={},
    )
    for name in ("tight_21", "tight_25", "simpler_25"):
        selected = [row for key, row in scenarios.items() if key[0] == name]
        agreement["scenarios"][name] = {
            k: sum(int(r[k]) for r in selected)
            for k in ("tests", "raw_below_05", "adjusted_below_05", "near_boundaries")
        }
        agreement["scenarios"][name]["minimum_q"] = min(
            float(r["minimum_q"]) for r in selected
        )
        for field in ("p", "q"):
            agreement["scenarios"][name][f"{field}_changes_vs_reference"] = sum(
                (float(row[f"{name}_{field}"]) < 0.05)
                != (float(row[f"tight_21_{field}"]) < 0.05)
                for row in rows
            )
    return {
        "manuscript_values.csv": manuscript,
        "exploratory_sensitivity_comparison.csv": rows,
        "agreement.json": agreement,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="New folder for the tables")
    parser.add_argument("--fits", type=Path, default=TABLES)
    args = parser.parse_args()
    write_results(args.destination, generate(args.fits))
