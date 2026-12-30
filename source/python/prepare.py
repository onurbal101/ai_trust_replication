from itertools import product

import numpy as np
import pandas as pd
from inputs import require
from scipy import stats


def load_study(settings):
    paths = settings["paths"]
    people = pd.read_csv(paths["people"], dtype={"respondent_id": str}).set_index(
        "respondent_id"
    )
    codes = pd.read_csv(paths["coding"], dtype={"participant_id": str})
    topics = dict(zip(settings["topic_labels"], settings["topics"], strict=True))
    blank = codes.followup_category.eq("abstain")
    require(
        codes.participant_id.isin(people.index).all()
        and codes.condition.isin(["informative", "vague"]).all()
        and codes["item"].isin(topics).all()
        and codes.followup_category.isin(settings["categories"]).all()
        and codes["index"].notna().all()
        and codes["index"].is_unique
        and not codes.duplicated(["participant_id", "item", "follow_up_index"]).any()
        and codes.follow_up_index.ge(1).all()
        and codes.follow_up_index.mod(1).eq(0).all()
        and codes.exchange_completed.isna().equals(blank)
        and codes.loc[~blank, "exchange_completed"].isin([0, 1]).all(),
        "Check coded participant, topic, sequence, category and exchange status",
    )
    messages = codes.assign(
        respondent_id=codes.participant_id,
        topic=codes["item"].map(topics),
        condition=codes.condition.replace({"informative": "accurate"}),
    )
    flags = people[["is_submitted", "is_partial", "excluded_from_analysis"]]
    require(
        flags.dtypes.eq(bool).all(), "Eligibility flags must be complete Boolean values"
    )
    require(
        people.index.is_unique
        and people.index.notna().all()
        and people[["is_submitted", "is_partial", "excluded_from_analysis"]]
        .dtypes.eq(bool)
        .all()
        and people.is_submitted.all()
        and not people[["is_partial", "excluded_from_analysis"]].any().any(),
        "Check duplicate or missing respondent_id and participant eligibility flags",
    )
    checks = people.filter(regex=r"^attention_check__.*__passed$")
    require(
        checks.shape[1] == 3 and checks.dtypes.eq(bool).all(),
        "Invalid attention fields",
    )
    threshold = settings["failed_checks_to_exclude"]
    exclusions = settings["exclude_ids"]
    require(
        set(exclusions) <= set(people.index),
        "Unknown participant in exclude_ids. Check IDs against the export",
    )
    eligible = people.loc[
        (~checks).sum(axis=1).lt(threshold) & ~people.index.isin(exclusions)
    ]
    require(
        len(eligible) > 0
        and eligible.item__usage_frequency.dropna().isin(range(1, 6)).all(),
        "No eligible data or invalid AI-use frequency. Check status and frequency levels 1 to 5",
    )
    return eligible, messages, len(people)


def raw_alpha(items):
    complete = items.dropna()
    count = items.shape[1]
    require(
        len(complete) > 1 and complete.sum(axis=1).var() > 0,
        "Cannot estimate alpha. Check missing or constant items",
    )
    return count / (count - 1) * (1 - complete.var().sum() / complete.sum(axis=1).var())


def score_people(people, definitions):
    scores = people[["item__usage_frequency"]].rename(
        columns={"item__usage_frequency": "frequency"}
    )
    summaries = []
    for name, specification in definitions.items():
        columns = specification["items"]
        items = people[["item__" + item for item in columns]].copy()
        if name == "crt":

            def compare_answers(key):
                matches = items.eq(specification[key], axis="columns")
                return matches.astype(float).mask(items.isna())

            scores["intuitive"] = compare_answers("intuitive").sum(axis=1, skipna=False)
            items = compare_answers("correct")
            reference = people[["crt__" + item + "__correct" for item in columns]]
            score = items.sum(axis=1, skipna=False)
        else:
            for position in specification.get("reverse", []):
                column = items.columns[position - 1]
                items[column] = (
                    specification["high"] + specification["low"] - items[column]
                )
            require(
                (
                    items.isna()
                    | items.isin(range(specification["low"], specification["high"] + 1))
                )
                .all()
                .all(),
                f"Out-of-range item in {name}",
            )
            if specification["verify_items"]:
                reference = people[["scored__" + item for item in columns]]
            score = items.mean(axis=1, skipna=name == "loneliness")
        if specification["verify_items"]:
            np.testing.assert_allclose(
                items.to_numpy(float),
                reference.to_numpy(float),
                rtol=0,
                atol=0,
                err_msg=f"Item scoring mismatch for {name}",
            )
        complete = items.notna().all(axis=1)
        if "column" in specification:
            np.testing.assert_allclose(
                score[complete],
                people.loc[complete, specification["column"]],
                rtol=0,
                atol=1e-8,
                err_msg=f"Scale score mismatch for {name}",
            )
        scores[name] = score
        summaries.append(
            dict(
                measure=name,
                n=score.count(),
                mean=score.mean(),
                sd=score.std(),
                alpha_n=complete.sum(),
                alpha=raw_alpha(items),
            )
        )
    return scores, pd.DataFrame(summaries)


def build_trials(people, scores, messages, settings):
    require(
        scores.frequency.nunique() >= 3,
        "Nonlinear frequency tests require at least three observed levels",
    )
    standardized = scores.copy()
    standardized["use_centered"] = scores.frequency - scores.frequency.mean()
    for name in settings["moderators"].values():
        require(scores[name].std() > 0, f"Missing or constant moderator {name}")
        standardized[name + "_standardized"] = (
            scores[name] - scores[name].mean()
        ) / scores[name].std()

    blocks = []
    for topic in settings["topics"]:
        prefix = "chat__topic__" + topic + "__"
        block = people.filter(like=prefix).rename(
            columns=lambda column: column.removeprefix(prefix)
        )
        blocks.append(block.assign(topic=topic))
    trials = pd.concat(blocks).reset_index()
    require(
        trials.visited.dtype == bool
        and trials.visited.notna().all()
        and trials.visited.all()
        and trials.condition.isin(["vague", "accurate"]).all()
        and trials.follow_up.isin(["yes", "no"]).all()
        and trials.rating.isin(range(1, 6)).all()
        and pd.crosstab(trials.respondent_id, trials.condition)
        .eq(len(settings["topics"]) // 2)
        .all()
        .all(),
        "Check trial coverage, equal condition counts, ratings 1 to 5, visited flags and yes/no choices",
    )
    trials["informative"] = trials.condition.eq("accurate").astype(int)
    trials["choice"] = trials.follow_up.eq("yes").astype(int)
    trials["trust"] = trials.rating

    keys = ["respondent_id", "topic", "condition"]
    selected = messages.loc[messages.respondent_id.isin(people.index)]
    require(
        pd.MultiIndex.from_frame(selected[keys])
        .isin(pd.MultiIndex.from_frame(trials[keys]))
        .all(),
        "Coded trial and participant conditions differ",
    )
    units = selected.assign(nonempty=selected.followup_category.ne("abstain"))
    counts = units.groupby(keys).agg(
        attempts=("nonempty", "sum"),
        completed=("exchange_completed", "sum"),
        entries=("nonempty", "size"),
        last=("follow_up_index", "max"),
    )
    require(
        counts.entries.eq(counts["last"]).all()
        and counts.entries.eq(counts.attempts.clip(lower=1)).all()
        and len(counts) == trials.choice.sum(),
        "Invalid sequence, blank or follow-up coverage",
    )
    counts = counts[["attempts", "completed"]]
    trials = trials.join(counts, on=keys, validate="one_to_one").fillna(
        {"attempts": 0, "completed": 0}
    )
    trials["written"] = trials.completed.gt(0).astype(int)
    trials["attempted"] = trials.attempts.gt(0).astype(int)
    require(
        trials.completed.max() <= settings["attempt_cap"]
        and trials.attempted.le(trials.choice).all(),
        "Check follow-up status",
    )
    return (
        trials.join(standardized, on="respondent_id", validate="many_to_one")
        .sort_values(keys)
        .reset_index(drop=True)
    )


def summarize_trials(trials, settings):
    observed = trials.groupby("condition").agg(
        trials=("trust", "size"),
        trust=("trust", "mean"),
        trust_sd=("trust", "std"),
        yes=("choice", "sum"),
        choice_rate=("choice", "mean"),
        attempted=("attempted", "sum"),
        written=("written", "sum"),
        written_rate=("written", "mean"),
        attempts=("attempts", "sum"),
        capped_attempts=(
            "attempts",
            lambda counts: counts.clip(upper=settings["attempt_cap"]).sum(),
        ),
        completed=("completed", "sum"),
    )
    observed["attempted_rate"] = observed.attempted / observed.trials
    observed["yes_without_completion"] = observed.yes - observed.written
    return observed.reset_index()


def participant_correlations(trials, scores, settings):
    means = (
        trials.groupby(["respondent_id", "condition"])[["choice", "trust"]]
        .mean()
        .unstack()
    )
    means.columns = ["_".join(pair) for pair in means.columns]
    means["trust_gap"] = means.trust_accurate - means.trust_vague
    results = []
    for measure, outcome in product(settings["correlates"], means.columns):
        valid = scores[measure].dropna()
        test = stats.pearsonr(valid, means.loc[valid.index, outcome])
        interval = test.confidence_interval()
        results.append(
            dict(
                measure=measure,
                outcome=outcome,
                n=len(valid),
                r=test.statistic,
                lower=interval.low,
                upper=interval.high,
                p=test.pvalue,
                family="gaps" if outcome == "trust_gap" else measure,
            )
        )
    table = pd.DataFrame(results)
    table["q"] = table.groupby("family").p.transform(stats.false_discovery_control)
    return means, table
