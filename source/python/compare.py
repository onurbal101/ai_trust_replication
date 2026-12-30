import numpy as np
import pandas as pd
from inputs import read_json, require

KEYS = {
    "summary": ["condition"],
    "scales": ["measure"],
    "correlations": ["measure", "outcome"],
    "terms": ["model", "term"],
    "diagnostics": ["model"],
    "slopes": ["model", "condition"],
    "interactions": ["model"],
    "frequency": ["endpoint", "comparison"],
}


def differences(left, right, keys, fields):
    first = pd.DataFrame(left).set_index(keys).sort_index()
    second = pd.DataFrame(right).set_index(keys).sort_index()
    if not first.index.is_unique or not second.index.is_unique:
        raise ValueError("Duplicate results")
    pd.testing.assert_index_equal(first.index, second.index, exact=False)
    require(
        len(first) > 0 and len(fields) > 0,
        "Empty comparison table or no numeric fields",
    )
    result = {}
    for field in fields:
        difference = (first[field] - second[field]).abs()
        if not np.isfinite(difference).all():
            raise ValueError(field)
        result[field] = float(difference.max())
    return result


def compare_results(r, python):
    if r["settings"] != python["settings"]:
        raise ValueError("Different inputs or analysis settings")
    require(
        bool(r["followups"])
        == bool(python["followups"])
        == r["settings"]["include_coding"],
        "Coding results do not match the selected analysis",
    )
    followups = {}
    if r["settings"]["include_coding"]:
        for key, fields in {
            "models": ["sample", "analysis", "category", "term"],
            "counts": ["sample", "condition", "followup_category"],
        }.items():
            left = r["followups"][key]
            right = python["followups"][key]
            numeric = pd.DataFrame(left).select_dtypes("number").columns
            followups[key] = differences(left, right, fields, numeric)
            require(
                max(followups[key].values()) < 1e-7,
                f"Check follow-up {key}. R and Python differ.",
            )
    rows = []
    for table, keys in KEYS.items():
        fields = pd.DataFrame(r[table]).select_dtypes("number").columns
        maxima = differences(r[table], python[table], keys, fields)
        rows.append(
            dict(table=table, rows=len(r[table]), max_absolute_difference=maxima)
        )
        for field, maximum in maxima.items():
            limit = 1e-9
            if table in {"terms", "interactions", "diagnostics", "slopes", "frequency"}:
                limit = {
                    "estimate": 1e-5,
                    "se": 0.0005,
                    "lower": 0.001,
                    "upper": 0.001,
                    "p": 0.003,
                    "q": 0.003,
                    "people": 0,
                    "trials": 0,
                    "df": 0,
                }.get(field, 0.0001)
            if maximum > limit:
                raise ValueError(f"Inspect {table}.{field} discrepancy of {maximum}")
    aligned = pd.DataFrame(r["interactions"]).merge(
        pd.DataFrame(python["interactions"]),
        on="model",
        validate="one_to_one",
        suffixes=("_r", "_python"),
    )
    if not aligned.family_r.equals(aligned.family_python):
        raise ValueError("Inconsistent test families")
    return dict(
        tables=rows,
        followups=followups,
        adjusted_disagreements=aligned.loc[
            aligned.q_r.lt(0.05) != aligned.q_python.lt(0.05), "model"
        ].tolist(),
        raw_disagreements=aligned.loc[
            aligned.p_r.lt(0.05) != aligned.p_python.lt(0.05), "model"
        ].tolist(),
    )


def compare_files(directory, settings):
    for name in ("r.json", "python.json"):
        require(
            (directory / name).is_file(),
            f"Missing {name}. Run both analyses with the same TRUST_RESULTS folder first.",
        )
    r = read_json(directory / "r.json")
    python = read_json(directory / "python.json")
    require(
        r["settings"] == settings["metadata"],
        "Results do not match current settings. Rerun both reports with the same inputs.",
    )
    report = compare_results(r, python)
    require(
        not report["adjusted_disagreements"],
        f"Review different adjusted decisions {report['adjusted_disagreements']}",
    )
    return report


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    from inputs import configuration

    parser = argparse.ArgumentParser(
        description="Check paired numerical results without refitting."
    )
    parser.add_argument("directory", type=Path, nargs="?", default=Path("verification"))
    args = parser.parse_args()
    result = compare_files(args.directory, configuration())
    saved = args.directory / "comparison.json"
    if saved.is_file():
        require(
            read_json(saved) == result,
            "The saved comparison differs from the recalculation.",
        )
    print("Shared numerical results passed the comparison tolerances.")
    print("Unadjusted interaction decisions that differ:", result["raw_disagreements"])
    print(
        "Adjusted interaction decisions that differ:", result["adjusted_disagreements"]
    )
