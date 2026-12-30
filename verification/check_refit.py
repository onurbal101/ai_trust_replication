"""Check a new reference-data run against version 1.3.0, by model key."""

import argparse
import json
from pathlib import Path

from exploratory import MODEL_KEY, TABLES, compare_model, check, index, check_adjustment


def check_refit(folder):
    name = "exploratory_interactions.csv"
    reference = index(TABLES / name, MODEL_KEY)
    observed = index(folder / name, MODEL_KEY)
    check(reference.keys() == observed.keys(), "Expected all reference model keys.")
    for family, outcome in {(k[0], k[2]) for k in reference}:
        check_adjustment(
            [row for k, row in observed.items() if (k[0], k[2]) == (family, outcome)]
        )
    differences = {}
    for key, row in reference.items():
        result = compare_model(key, row, observed[key])
        fields = result["outside_tolerance"].split()
        if row["near_boundary"] != observed[key]["near_boundary"]:
            fields.append("near_boundary")
        for decision in ("p", "p_FDR"):
            if not result[decision + "_decision_agrees"]:
                fields.append(decision + "_decision")
        if fields:
            differences[" / ".join(key)] = fields
    return differences


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    differences = check_refit(parser.parse_args().folder)
    if differences:
        print(json.dumps(differences, indent=2))
        raise SystemExit("Inspect numerical differences from the released reference.")
    print("All 77 reference fits agree within tolerance.")
