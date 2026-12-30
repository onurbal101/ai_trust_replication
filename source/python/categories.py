import numpy as np
import pandas as pd
import statsmodels.api as sm
from inputs import require
from scipy.stats import false_discovery_control

KEYS = ["respondent_id", "topic", "condition"]


def fit_categories(trials, written, targets):
    results = []
    for target in targets:
        present = written.loc[
            written.followup_category.eq(target), KEYS
        ].drop_duplicates()
        occurrence = trials.merge(
            present.assign(binary=1), how="left", on=KEYS, validate="one_to_one"
        ).fillna({"binary": 0})
        composition = written.assign(
            binary=written.followup_category.eq(target).astype(int)
        )
        for analysis, rows in [
            ("occurrence_gee", occurrence),
            ("composition", composition),
        ]:
            complete = rows.dropna(subset=["frequency"])
            require(
                complete.binary.nunique() == 2,
                f"Constant outcome in {target} {analysis}",
            )
            fit = sm.GEE.from_formula(
                "binary ~ informative + C(topic) + use_centered",
                groups="respondent_id",
                data=complete,
                family=sm.families.Binomial(),
                cov_struct=sm.cov_struct.Independence(),
            ).fit(cov_type="robust")
            require(
                fit.converged and np.isfinite(fit.bse).all() and (fit.bse > 0).all(),
                f"Invalid GEE fit for {target} {analysis}. Check sparse cells",
            )
            for term in ["informative", "use_centered"]:
                lower, upper = np.exp(fit.conf_int().loc[term])
                results.append(
                    dict(
                        analysis=analysis,
                        category=target,
                        term=term,
                        people=complete.respondent_id.nunique(),
                        count=len(complete),
                        coefficient=fit.params[term],
                        se=fit.bse[term],
                        p=fit.pvalues[term],
                        odds_ratio=np.exp(fit.params[term]),
                        lower=lower,
                        upper=upper,
                    )
                )
    table = pd.DataFrame(results)
    table["q"] = table.groupby(["analysis", "term"]).p.transform(
        false_discovery_control
    )
    return table
