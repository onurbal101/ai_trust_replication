"""Render the complete exploratory fit comparison in HTML and PDF."""

import csv
from pathlib import Path


from inputs import require

OUTCOMES = {
    "written_followup": "Submission",
    "category_occurrence": "Occurrence",
    "category_composition": "Composition",
}
GROUPS = {"Godspeed": "Godspeed", "UCLA_MAILS": "UCLA / MAILS"}
PRIMARY, CHECK, SIMPLE = "tight_21", "tight_25", "simpler_25"


def read(folder, name):
    with (folder / f"exploratory_{name}.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        return list(csv.DictReader(stream))


def decimal(value, precision=3):
    return f"{float(value):.{precision}f}".lstrip("0")


def table(headings, rows, text_columns=2):
    def line(cells):
        return "| " + " | ".join(cells) + " |"

    rules = ["---" if n < text_columns else "---:" for n in range(len(headings))]
    return "\n".join([line(headings), line(rules), *map(line, rows)])


def matched(rows, scenario):
    return [r for r in rows if r["scenario"] == scenario]


def summary(families, models):
    by_group = {(r["scenario"], r["family"], r["outcome"]): r for r in families}
    rows = []
    for group, label in GROUPS.items():
        for outcome, name in OUTCOMES.items():
            main, fine, simple = [
                by_group[s, group, outcome] for s in (PRIMARY, CHECK, SIMPLE)
            ]
            values = [
                main["printed_minimum"],
                main["v120_min"],
                main["minimum_q"],
                fine["minimum_q"],
                simple["minimum_q"],
            ]
            rows.append([label, name, main["tests"], *map(decimal, values)])
    comparison = table(
        ["Measures", "Outcome", "Tests", "Draft", "v1.2.0", "21", "25", "Simple"], rows
    )
    primary = matched(models, PRIMARY)
    minimum = decimal(min(float(r["q"]) for r in primary))
    hits = sum(float(r["p"]) < 0.05 for r in primary)
    require(
        all(float(r["q"]) >= 0.05 for r in models),
        "Review the conclusion before publishing.",
    )
    require(
        all(r["matches_printed"] == "TRUE" for r in matched(families, PRIMARY)),
        "Review the manuscript comparison.",
    )
    return f"""# All 77 exploratory interactions

## What changes with tighter fitting?

> **None of the 77 interactions met the adjusted .05 threshold.** With tighter fitting, {hits} raw p values were below .05. The smallest adjusted p value was {minimum}. The higher integration order and the simpler models gave the same adjusted decisions.

We tested whether the difference in follow-up behaviour after informative versus vague answers varied with five Godspeed ratings, UCLA loneliness or MAILS AI literacy. Each model included one standardized moderator, topic and centred AI-use frequency.

### Smallest adjusted p value in each family

{comparison}

The draft column gives the six numbers supplied for the manuscript. The authors’ reconstruction and version 1.2.0 agree at this precision. Columns 21 and 25 give the tighter fits at two integration orders. Simple uses alternative random effects for Disagree and Divert. Each column uses Benjamini–Hochberg adjustment within each row of the table.

### Which values should we report?

Version 1.3.3 uses the complete 21-point run as its reference. The models and integration order are unchanged. All 42 mixed models gave higher log likelihoods. All six minima match the draft to three decimals.

The team examined the manuscript discrepancies before choosing these checks. Agreement after rounding cannot establish the original settings or reproduce every historical coefficient. The original exploratory code was unavailable.

### Suggested Results text

“We tested 77 exploratory interactions between information quality and individual differences in follow-up behaviour. None met the .05 threshold after adjustment within the six test families (minimum adjusted p = {minimum}). This conclusion held with additional integration points and with simpler random effects for Disagree and Divert.”"""


def diagnostics(models, attempts):
    primary, higher, simpler = [matched(models, s) for s in (PRIMARY, CHECK, SIMPLE)]
    mixed = [
        (a, b) for a, b in zip(primary, higher, strict=True) if a["method"] != "gee"
    ]
    failures = [r for r in attempts if r["accepted"] == "FALSE"]
    checks = []
    for category in ("disagree", "divert"):
        subset = [(a, b) for a, b in mixed if a["category"] == category]
        counts = [
            str(sum(pair[i]["near_boundary"] == "TRUE" for pair in subset))
            for i in (0, 1)
        ]
        checks.append(
            [
                category.title(),
                "Slope SD < .05" if category == "disagree" else "Abs. corr. > .995",
                *counts,
                "Intercept only" if category == "disagree" else "Zero correlation",
            ]
        )
    flags = table(["Code", "Warning", "21", "25", "Simpler model"], checks)
    delta = {
        k: max(abs(float(a[k]) - float(b[k])) for a, b in mixed)
        for k in ("b", "SE", "q")
    }
    improved = sum(float(a["delta_log_lik_21"]) > 0 for a, _ in mixed)
    counts = []
    for label, group in zip(
        ("Reference 21", "Tighter 25", "Simpler 25"),
        (primary, higher, simpler),
        strict=True,
    ):
        counts.append(
            [
                label,
                str(sum(float(r["p"]) < 0.05 for r in group)),
                str(sum(r["raw_change"] == "TRUE" for r in group)),
                str(sum(r["adjusted_change"] == "TRUE" for r in group)),
                decimal(min(float(r["q"]) for r in group)),
            ]
        )
    decisions = table(
        ["Run", "Raw p < .05", "Raw changes", "Adjusted changes", "Min. q"], counts, 1
    )
    return f"""## How stable are the estimates?

### One protocol for each model type

**42 logistic mixed models.** Seven tested whether a participant submitted a follow-up. Another 35 tested whether a category occurred at least once on a trial. We used adaptive Gauss–Hermite quadrature with 21 points per random-effect dimension, then repeated all 42 fits with 25 points. We tightened the BFGS relative tolerance from 10⁻⁸ to 10⁻¹⁰. At 21 points, {improved} of 42 log likelihoods increased relative to version 1.2.0.

**35 logistic GEEs.** These models estimate the category of a submitted message within the capped set. We used working independence and participant-clustered robust standard errors. With tolerance 10⁻¹⁰ and up to 100 iterations, the largest absolute coefficient change was below 10⁻¹². GEEs use no quadrature. Each comparison reuses the same 35 results.

### Checks on random effects

{flags}

Counts show flags out of seven models per category. A small slope variance or a correlation close to one can make separate random effects hard to estimate. We therefore fitted 14 simpler models at 25 points and repeated the adjustment. The other 63 estimates stayed fixed.

**{len(failures)} unsuccessful attempts** were excluded across both integration orders. We added further starting values after three attempts failed. All 84 retained full mixed fits passed the positive Hessian check. A positive Hessian alone cannot rule out weak estimation near a boundary.

### How much did the results change?

{decisions}

Changes count tests that crossed .05 compared with version 1.2.0. Across the 42 mixed models, the largest absolute differences between 21 and 25 points were {delta["b"]:.5f} for the coefficient, {delta["SE"]:.5f} for the standard error and {delta["q"]:.5f} for the adjusted p value.

The sample began with 315 participants. Screening retained 314. Each fit used the same complete cases as its version 1.2.0 counterpart. The data do not establish that moderation is absent."""


def details(models, attempts):
    primary = matched(models, PRIMARY)
    hits = sorted(
        (r for r in primary if float(r["p"]) < 0.05), key=lambda r: float(r["p"])
    )
    estimates = table(
        ["Measure", "Outcome", "Code", "b", "Raw p", "Adjusted p"],
        [
            [
                r["moderator"],
                OUTCOMES[r["outcome"]],
                r["category"].title() or "Any",
                f"{float(r['b']):.3f}",
                decimal(r["p"]),
                decimal(r["q"]),
            ]
            for r in hits
        ],
        3,
    )
    recovered = [
        r for r in attempts if r["accepted"] == "TRUE" and int(r["attempt"]) > 1
    ]
    retries = table(
        ["Measure", "Code", "Points", "Attempts", "b", "SE", "Raw p"],
        [
            [
                r["moderator"],
                r["category"].title(),
                r["integration"],
                r["attempt"],
                f"{float(r['b']):.4f}",
                f"{float(r['SE']):.4f}",
                decimal(r["p"], 4),
            ]
            for r in recovered
        ],
    )
    return [
        f"""## Which tests had small raw p values?

The table shows all {len(hits)} interactions with a raw p value below .05. Each model includes one moderator. The last column accounts for the number of tests in its family.

{estimates}

### How to read an interaction

A positive coefficient means that the contrast in log odds between informative and vague answers increases as the moderator increases by one standard deviation. A negative coefficient means that the contrast decreases.

For example, the raw interaction between anthropomorphism and condition for Reask was negative. The adjusted p value was .090. The study gives insufficient evidence to claim that perceived human likeness changes this response to answer quality.

### Three outcomes answer three questions

- **Submission.** Did the participant submit at least one message on a trial? An attempt counts even if the system did not complete the exchange.
- **Occurrence.** Did the trial contain a message with this code? Trials without a submission count as zero.
- **Composition.** Among the first two submissions per trial, what proportion had this code? All eight nonblank categories contribute to the denominator.

The five Godspeed scales yield families of 5, 25 and 25 tests. UCLA and MAILS yield families of 2, 10 and 10. A change in the mix of submitted messages need not imply a change in the probability of asking a question.""",
        """## What changed from the earlier analysis?

### Reference and reconstruction

The team supplied six rounded manuscript values and a later reconstruction of all 77 tests. The original exploratory script was unavailable. We used the same participants, trials and standardized predictors as the reconstruction.

The tighter fits agree with the reconstruction on all coefficient signs and on all decisions before and after adjustment. The estimates differ beyond the strict numerical tolerance in the 42 mixed models. The 35 GEE results agree within tolerance.

### Why the occurrence minima moved

The Godspeed minimum changed from .469 to .414. Likeability × Disagree sets the minimum at rank 2 of 25. Its raw p value fell from .03754 to .03314. Multiplying by 25 and dividing by 2 gives about .414.

The UCLA and MAILS minimum changed from .542 to .540. MAILS × Ask sets the minimum at rank 4 of 10. Its raw p value changed from .21691 to .21598. The adjusted minimum is about .540.

### Why the team changed the reference

Version 1.2.0 checked six selected fits after discrepancies appeared. Version 1.3.3 applies the same fitting procedure across all eligible models. We kept the first fit that passed the numerical checks. No rule selected a fit by its p value or its agreement with the manuscript.

> The 21-point estimates are the reporting reference. The 25-point run checks integration accuracy. The simpler models test sensitivity to the random effects. All three analyses support the same statistical conclusion.

The previous targeted fits and the authors’ reconstruction remain available for review. A rounded match does not identify the original software settings.""",
        f"""## How did we handle unstable fits?

We retained the original participant intercept and condition slope for the mixed models. We allowed them to correlate except for Disagree. Four combinations of moderator and integration order required new starting values. This table gives the accepted fit in each case.

{retries}

### Acceptance checks

We checked convergence, finite estimates and standard errors, positive curvature and warnings from the optimizer. At 21 points we also checked that the log likelihood did not fall more than 0.00001 below the earlier 21-point value.

We first used the earlier covariance with the default fixed-effect start. Retries used ordinary logistic estimates, package defaults, the complete earlier fit and a fixed positive covariance matrix, in that order. We added the final two options after the first three attempts failed.

The audit retains the failed fits. A boundary flag indicates that a random effect can be difficult to estimate even after the fit passes these tests.

### Sensitivity to the random effects

Five Disagree models had a slope standard deviation below .05 at 21 points. All seven Divert models had an intercept–slope correlation above .995. We fitted all seven Disagree models with a random intercept only and all seven Divert models with independent intercepts and slopes. We recalculated the full adjustments in each affected family.

### Scope of this report

The remaining pages give all 77 interactions. The separate R and Python reports cover the main trust and follow-up analyses. The additional tests here do not measure whether participants could explicitly classify answers as vague.""",
    ]


def appendix(models):
    primary, higher, simpler = [matched(models, s) for s in (PRIMARY, CHECK, SIMPLE)]
    pages = []
    for outcome, name in OUTCOMES.items():
        groups = (
            [list(GROUPS)] if outcome == "written_followup" else [[g] for g in GROUPS]
        )
        for group in groups:
            rows = []
            for main, fine, simple in zip(primary, higher, simpler, strict=True):
                if main["family"] not in group or main["outcome"] != outcome:
                    continue
                values = [
                    main["moderator"],
                    main["category"].title() or "Any",
                    main["participants"],
                    *(f"{float(main[k]):.4f}" for k in ("b", "SE")),
                    *(
                        decimal(v, 4)
                        for v in (
                            main["p"],
                            main["old_q"],
                            main["q"],
                            fine["q"],
                            simple["q"],
                        )
                    ),
                ]
                values.append(
                    " / ".join(
                        t
                        for t, r in (("21", main), ("25", fine))
                        if r["near_boundary"] == "TRUE"
                    )
                    or "–"
                )
                rows.append(values)
            label = " and ".join(GROUPS[g] for g in group)
            matrix = table(
                [
                    "Measure",
                    "Code",
                    "N",
                    "b",
                    "SE",
                    "p",
                    "q old",
                    "q 21",
                    "q 25",
                    "q S",
                    "Flag",
                ],
                rows,
            )
            pages.append(f"""## {name} · {label}

**{len(rows)} interactions.** N counts participants. The coefficient b, standard error SE and raw p refer to the new reference fit. A positive b means that the informative versus vague log odds contrast increases as the moderator increases.

{matrix}

**q** is the adjusted p value. Old refers to version 1.2.0. S uses simpler models for Disagree and Divert occurrence. Flag gives the integration orders with a boundary warning. For composition, all three new columns use the same GEE fit.""")
    return pages


def report_text(folder):
    models = read(folder, "models")
    require(
        len(models) == 231 and len(matched(models, PRIMARY)) == 77,
        "Incomplete comparison.",
    )
    require(
        all(abs(float(r["delta_b"])) < 1e-12 for r in models if r["method"] == "gee"),
        "Review GEE differences.",
    )
    require(
        all(float(r["delta_log_lik_21"]) > 0 for r in models if r["method"] == PRIMARY),
        "Review 21-point log likelihoods.",
    )
    pages = [
        summary(read(folder, "scenarios"), models),
        diagnostics(models, read(folder, "attempts")),
        *details(models, read(folder, "attempts")),
        *appendix(models),
    ]
    return "\n\n".join(pages) + "\n"


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    print(report_text(root / "output/reference/tables"), end="")
