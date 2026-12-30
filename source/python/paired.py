import pandas as pd
from categories import KEYS, fit_categories


def message_sets(trials, settings, messages):
    columns = KEYS + ["follow_up_index", "followup_category", "exchange_completed"]
    entries = (
        messages.loc[messages.followup_category.ne("abstain"), columns]
        .merge(trials, on=KEYS, validate="many_to_one")
        .sort_values(KEYS + ["follow_up_index"])
    )
    return {
        "capped": entries.loc[
            entries.follow_up_index.le(settings["attempt_cap"])
        ].copy(),
        "completed": entries.loc[entries.exchange_completed.eq(1)].copy(),
    }


def category_counts(trials, entries):
    categories = pd.MultiIndex.from_product(
        [trials.condition.unique(), entries.followup_category.unique()],
        names=["condition", "followup_category"],
    )
    groups = ["condition", "followup_category"]
    counts = entries.groupby(groups).size().rename("messages").to_frame()
    counts["trials_with_code"] = (
        entries.drop_duplicates(KEYS + ["followup_category"]).groupby(groups).size()
    )
    counts = counts.reindex(categories, fill_value=0).reset_index()
    counts["trials"] = counts.condition.map(trials.condition.value_counts())
    counts["trial_pct"] = 100 * counts.trials_with_code / counts.trials
    counts["message_pct"] = (
        100 * counts.messages / counts.groupby("condition").messages.transform("sum")
    )
    return counts


def analyze_messages(trials, samples, targets):
    tables = {
        "models": pd.concat(
            [
                fit_categories(trials, entries, targets).assign(sample=name)
                for name, entries in samples.items()
            ]
        ),
        "counts": pd.concat(
            [
                category_counts(trials, entries).assign(sample=name)
                for name, entries in samples.items()
            ]
        ),
    }
    return tables
