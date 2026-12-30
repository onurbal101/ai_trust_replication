import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MultipleLocator, PercentFormatter
from presentation import CONDITIONS, INK, chart_theme, show_chart


def followup_rates(observed, *, preview=False):
    summary = observed.set_index("condition")
    outcomes = ["choice_rate", "attempted_rate"]
    with chart_theme():
        figure, axis = plt.subplots(figsize=(9, 3.5), layout="constrained")
        for condition, offset, label in [
            ("accurate", 0.18, "Informative"),
            ("vague", -0.18, "Vague"),
        ]:
            rates = summary.loc[condition, outcomes].to_numpy(dtype=float)
            bars = axis.barh(
                np.array([1, 0]) + offset,
                rates,
                height=0.27,
                color=CONDITIONS[condition],
                label=label,
            )
            axis.bar_label(bars, labels=[f"{rate:.1%}" for rate in rates], padding=6)
        axis.set_yticks([1, 0], ["Chose Yes", "Submitted a message"])
        axis.set_xlim(0, max(0.7, observed[outcomes].max().max() + 0.14))
        axis.xaxis.set_major_locator(MultipleLocator(0.2))
        axis.margins(y=0.13)
        axis.xaxis.set_major_formatter(PercentFormatter(1, 0))
        axis.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncol=2, frameon=False)
        axis.set_xlabel("Share of trials within each condition")
        return show_chart(
            figure,
            "Observed shares of trials with a Yes choice or a submitted message.",
            preview=preview,
        )


def trust_gap(interactions, *, preview=False):
    forest = interactions.loc[interactions.endpoint.eq("trust")].sort_values("estimate")
    with chart_theme():
        figure, axis = plt.subplots(figsize=(9, 5.3), layout="constrained")
        axis.xaxis.set_major_locator(MultipleLocator(0.2))
        axis.axvline(0, color="#768D95", linestyle="--", linewidth=1.2)
        axis.hlines(
            forest.moderator, forest.lower, forest.upper, color="#559B9D", linewidth=2.5
        )
        axis.scatter(forest.estimate, forest.moderator, s=70, color=INK, zorder=3)
        axis.set_xlabel("Change in the trust gap (points per SD)  ·  95% CI")
        return show_chart(
            figure,
            "Interaction estimates and confidence intervals for all trust moderators.",
            preview=preview,
        )


def trait_slopes(slopes, *, preview=False):
    with chart_theme():
        figure, axis = plt.subplots(figsize=(9, 3.3), layout="constrained")
        for condition, offset, label, marker in [
            ("accurate", 0.12, "Informative", "o"),
            ("vague", -0.12, "Vague", "^"),
        ]:
            subset = slopes.loc[slopes.condition.eq(condition)].set_index("model")
            effects = subset.loc[["trust.CRT", "trust.PRS"]]
            axis.errorbar(
                effects.estimate,
                np.array([0, 1]) + offset,
                xerr=effects.upper - effects.estimate,
                fmt=marker,
                color=CONDITIONS[condition],
                label=label,
                markersize=8,
                linewidth=2,
            )
        axis.set_yticks([0, 1], ["CRT", "PRS"])
        axis.axvline(0, color="#768D95", linestyle="--", linewidth=1.2)
        axis.set_xlabel("Trust points per SD")
        axis.margins(y=0.28)
        axis.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncol=2, frameon=False)
        return show_chart(
            figure, "Rating slopes within each condition.", preview=preview
        )


def category_effects(category_models):
    return category_models.loc[
        category_models["sample"].eq("capped") & category_models.term.eq("informative")
    ]


def category_odds(category_models, settings, *, preview=False):
    condition_effects = category_effects(category_models)
    with chart_theme():
        figure, axes = plt.subplots(
            1, 2, figsize=(10, 4), sharey=True, layout="constrained"
        )
        for axis, model, label in zip(
            axes, ["occurrence_gee", "composition"], ["Across trials", "Among messages"]
        ):
            estimates = condition_effects.loc[condition_effects.analysis.eq(model)]
            effects = estimates.set_index("category").loc[settings["targets"]]
            axis.axvline(1, color="#768D95", linestyle="--", linewidth=1.2)
            axis.hlines(
                effects.index,
                effects.lower,
                effects.upper,
                color="#559B9D",
                linewidth=2,
            )
            axis.scatter(effects.odds_ratio, effects.index, color=INK, s=50, zorder=3)
            axis.set_xscale("log")
            axis.set_xticks(
                [0.05, 0.1, 0.25, 0.5, 1, 2, 4],
                [".05", ".1", ".25", ".5", "1", "2", "4"],
            )
            axis.set_title(label, fontsize=13)
            axis.margins(y=0.15)
        axes[0].invert_yaxis()
        figure.supxlabel("Population-average odds ratio  ·  95% CI", fontsize=12)
        return show_chart(
            figure, "Population-average odds ratios by category.", preview=preview
        )


def render_figures(results, settings):
    tables = results["tables"]
    return {
        "followup_rates": followup_rates(tables["summary"]),
        "trust_gap": trust_gap(tables["interactions"]),
        "trait_slopes": trait_slopes(tables["slopes"]),
        "category_odds": category_odds(results["followups"]["models"], settings),
    }
