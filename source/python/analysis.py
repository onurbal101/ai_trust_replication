import numpy as np
from inputs import configuration, export_results, read_json, require
from models import fit_models, test_frequency
from paired import analyze_messages, message_sets
from prepare import (
    build_trials,
    load_study,
    participant_correlations,
    score_people,
    summarize_trials,
)


def prepare_analysis(settings):
    participants, messages, initial = load_study(settings)
    definitions = read_json("input/scales.json")
    scores, scales = score_people(participants, definitions)
    trials = build_trials(participants, scores, messages, settings)
    sets = (
        message_sets(trials, settings, messages) if settings["include_coding"] else None
    )
    means, correlations = participant_correlations(trials, scores, settings)
    return dict(
        initial=initial,
        scores=scores,
        scales=scales,
        trials=trials,
        sets=sets,
        means=means,
        correlations=correlations,
        summary=summarize_trials(trials, settings),
        definitions=definitions,
    )


def analyze(data, settings):
    trials = data["trials"]
    followups = (
        analyze_messages(trials, data["sets"], settings["targets"])
        if settings["include_coding"]
        else None
    )
    models = fit_models(trials, settings)
    frequency = test_frequency(trials, settings, models)
    tables = {name: data[name] for name in ["summary", "scales", "correlations"]}
    return dict(
        tables=dict(**tables, frequency=frequency, **models), followups=followups
    )


def records(tables):
    def rows(name, frame):
        checked = (
            frame.drop(columns=["max_binary_score"]) if name == "diagnostics" else frame
        )
        require(
            not checked.empty
            and not checked.isna().any().any()
            and np.isfinite(checked.select_dtypes("number")).all().all(),
            f"Incomplete or non-finite {name}. Inspect sample size, missing scores and convergence",
        )
        return frame.astype(object).where(frame.notna(), None).to_dict("records")

    return {name: rows(name, frame) for name, frame in tables.items()}


def result_record(results, settings):
    followups = results["followups"]
    return dict(
        settings=settings["metadata"],
        followups=records(followups) if followups else None,
        **records(results["tables"]),
    )


if __name__ == "__main__":
    config = configuration()
    data = prepare_analysis(config)
    results = analyze(data, config)
    export_results(result_record(results, config))
