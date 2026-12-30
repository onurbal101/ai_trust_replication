from itertools import product

import numpy as np
import pandas as pd
from scipy import optimize, stats
from scipy.special import expit
from statsmodels.regression.mixed_linear_model import MixedLM


def conditional_modes(offset, response, design):
    dimension = design.shape[-1]
    modes = np.zeros((len(response), dimension, 1))
    transpose = design.swapaxes(1, 2)
    identity = np.eye(dimension)
    for _ in range(120):
        logits = offset + design @ modes
        probabilities = expit(logits)
        residual = response - probabilities
        weights = probabilities * (1 - probabilities)
        precision = identity + transpose @ (weights * design)
        step = np.linalg.solve(precision, transpose @ residual - modes)
        if np.max(np.abs(step)) < 1e-10:
            return modes, logits, residual, weights, precision
        modes += step / np.maximum(
            1, np.abs(design @ step).max(axis=1, keepdims=True) / 2
        )
    raise ArithmeticError("Participant mode did not converge")


def laplace_objective(parameters, fixed, random, response):
    dimension = random.shape[-1]
    triangle = np.tril_indices(dimension)
    factor = np.zeros((dimension, dimension))
    factor[triangle] = parameters[fixed.shape[-1] :]
    design = random @ factor
    offset = fixed @ parameters[: fixed.shape[-1], None]
    modes, logits, residual, weights, precision = conditional_modes(
        offset, response, design
    )
    objective = np.sum(np.logaddexp(0, logits) - response * logits)
    objective += 0.5 * (np.square(modes).sum() + np.linalg.slogdet(precision)[1].sum())

    projected = design @ np.linalg.inv(precision)
    leverage = (projected * design).sum(axis=-1, keepdims=True)
    curvature = 0.5 * leverage * weights * (1 - 2 * expit(logits))
    correction = projected.swapaxes(1, 2) @ curvature
    adjusted = residual - curvature + weights * (design @ correction)
    gradient_fixed = (fixed * adjusted).sum(axis=(0, 1))
    gradient_design = (
        adjusted @ modes.swapaxes(1, 2)
        - weights * projected
        - residual @ correction.swapaxes(1, 2)
    )
    gradient_factor = (random.swapaxes(1, 2) @ gradient_design).sum(axis=0)
    return objective, -np.r_[gradient_fixed, gradient_factor[triangle]]


def fit_binary(fixed, random, response):
    dimension = random.shape[-1]
    start = np.r_[
        np.zeros(fixed.shape[-1]), np.eye(dimension)[np.tril_indices(dimension)]
    ]

    def objective(parameters):
        return laplace_objective(parameters, fixed, random, response)

    fit = optimize.minimize(
        objective, start, jac=True, method="BFGS", options={"gtol": 1e-6}
    )
    parameters = fit.x
    if not fit.success:
        if (
            fit.status != 2
            or not np.isfinite(fit.jac).all()
            or np.max(np.abs(fit.jac)) > 1e-5
        ):
            raise ArithmeticError(
                f"Binary likelihood optimization failed. {fit.message}"
            )
        refinement = optimize.root(lambda point: objective(point)[1], parameters)
        if not refinement.success:
            raise ArithmeticError(f"Score refinement failed. {refinement.message}")
        parameters = refinement.x
    loss, gradient = objective(parameters)
    if (
        not np.isfinite(loss)
        or not np.isfinite(gradient).all()
        or np.max(np.abs(gradient)) > 1e-6
    ):
        raise ArithmeticError("Binary likelihood failed the final gradient check")
    factor = np.zeros((dimension, dimension))
    factor[np.tril_indices(dimension)] = parameters[fixed.shape[-1] :]
    if np.linalg.eigvalsh(factor @ factor.T).min() <= 1e-8:
        raise ArithmeticError("Singular participant covariance. Inspect random slopes.")
    step = 1e-4
    hessian = np.column_stack(
        [
            (
                objective(parameters + direction)[1]
                - objective(parameters - direction)[1]
            )
            / (2 * step)
            for direction in np.eye(len(start)) * step
        ]
    )
    hessian = (hessian + hessian.T) / 2
    if np.linalg.eigvalsh(hessian).min() <= 0:
        raise ArithmeticError("Non-positive information matrix")
    count = fixed.shape[-1]
    covariance = np.linalg.inv(hessian)[:count, :count]
    return parameters[:count], covariance, -loss, len(start), np.max(np.abs(gradient))


def fit_one(trials, settings, endpoint, moderator="none", usage="linear"):
    outcome = endpoint.removesuffix("_intercept")
    block_size = len(settings["topics"])
    selected = (
        trials.dropna(subset=["frequency"])
        .sort_values(["respondent_id", "topic"])
        .copy()
    )
    if moderator != "none":
        selected["trait"] = selected[
            settings["moderators"][moderator] + "_standardized"
        ]
        selected = selected.dropna(subset=["trait"])
    if (
        selected.empty
        or selected.duplicated(["respondent_id", "topic"]).any()
        or not selected.groupby("respondent_id").size().eq(block_size).all()
    ):
        raise ValueError(
            "Expected complete participant blocks with one row per configured topic"
        )
    fixed = pd.DataFrame({"(Intercept)": 1.0, "informative": selected.informative})
    fixed = fixed.join(
        pd.get_dummies(
            pd.Series(
                pd.Categorical(selected.topic, categories=settings["topics"]),
                index=selected.index,
            ),
            prefix="topic",
            prefix_sep="",
            drop_first=True,
        )
    )
    if usage == "linear":
        fixed["use_centered"] = selected.use_centered
    if usage == "categorical":
        fixed = fixed.join(pd.get_dummies(selected.frequency, drop_first=True))
    if moderator != "none":
        fixed["trait"] = selected.trait
        fixed["informative:trait"] = selected.informative * selected.trait
    random = fixed.iloc[:, : 1 if endpoint == "choice_intercept" else 2].to_numpy(float)
    design = fixed.to_numpy(float)
    response = selected[outcome].to_numpy(float)
    if np.linalg.matrix_rank(design) != design.shape[1] or np.unique(response).size < 2:
        raise ArithmeticError(
            f"Rank-deficient design or constant response in {endpoint} {moderator}"
        )
    if outcome == "trust":
        model = MixedLM(
            response, design, groups=selected.respondent_id.to_numpy(), exog_re=random
        )
        fit = model.fit(reml=False, method="lbfgs")
        if not fit.converged or np.linalg.eigvalsh(fit.cov_re).min() <= 0:
            raise ArithmeticError("Inspect Gaussian mixed model")
        estimates = fit.fe_params
        covariance = fit.cov_params()[: len(estimates), : len(estimates)]
        likelihood, count, score = fit.llf, len(fit.params) + 1, None
    else:
        estimates, covariance, likelihood, count, score = fit_binary(
            design.reshape(-1, block_size, design.shape[1]),
            random.reshape(-1, block_size, random.shape[1]),
            response.reshape(-1, block_size, 1),
        )
    label = endpoint if moderator == "none" else f"{endpoint}.{moderator}"
    if not np.isfinite(covariance).all() or np.any(np.diag(covariance) <= 0):
        raise ArithmeticError(f"Invalid variance in {label}")
    errors = np.sqrt(np.diag(covariance))
    critical = stats.norm.ppf(0.975)
    terms = pd.DataFrame(
        dict(
            model=label,
            term=fixed.columns,
            estimate=estimates,
            se=errors,
            p=2 * stats.norm.sf(abs(estimates / errors)),
            lower=estimates - critical * errors,
            upper=estimates + critical * errors,
        )
    )
    diagnostic = dict(
        model=label,
        people=selected.respondent_id.nunique(),
        trials=len(selected),
        log_likelihood=likelihood,
        aic=2 * (count - likelihood),
        max_binary_score=score,
    )
    slopes = []
    if moderator != "none":
        for condition, indicator in [("vague", 0), ("accurate", 1)]:
            contrast = np.array([1, indicator])
            estimate = contrast @ estimates[-2:]
            error = np.sqrt(contrast @ covariance[-2:, -2:] @ contrast)
            slopes.append(
                dict(
                    model=label,
                    condition=condition,
                    estimate=estimate,
                    se=error,
                    lower=estimate - critical * error,
                    upper=estimate + critical * error,
                )
            )
    return terms, diagnostic, slopes


def fit_models(trials, settings):
    primary = product(["trust", "choice"], ["none", *settings["moderators"]])
    sensitivity = product(
        ["choice_intercept", "written", "attempted"],
        ["none", *settings["families"]["core"]],
    )
    plan = [*primary, *sensitivity]

    def estimate(endpoint, moderator):
        try:
            return fit_one(trials, settings, endpoint, moderator)
        except (ValueError, ArithmeticError, np.linalg.LinAlgError) as error:
            raise ArithmeticError(
                f"Failed to fit {endpoint} with {moderator}. {error}"
            ) from error

    fits = [estimate(*specification) for specification in plan]
    terms = pd.concat([fit[0] for fit in fits], ignore_index=True)
    diagnostics = pd.DataFrame([fit[1] for fit in fits])
    slopes = pd.DataFrame([row for fit in fits for row in fit[2]])
    interactions = terms.loc[terms.term.eq("informative:trait")].copy()
    interactions[["endpoint", "moderator"]] = interactions.model.str.split(
        ".", expand=True
    )
    groups = {
        key: group
        for group, keys in settings["families"].items()
        for key in ([keys] if isinstance(keys, str) else keys)
    }
    interactions["family"] = (
        interactions.endpoint + "." + interactions.moderator.map(groups)
    )
    interactions.loc[interactions.moderator == "Intuitive", "family"] = "intuitive"
    interactions["q"] = interactions.groupby("family").p.transform(
        stats.false_discovery_control
    )
    return dict(
        terms=terms, diagnostics=diagnostics, slopes=slopes, interactions=interactions
    )


def test_frequency(trials, settings, models):
    tests = []
    for endpoint in ["trust", "choice"]:
        likelihood = (
            models["diagnostics"].set_index("model").at[endpoint, "log_likelihood"]
        )
        baseline = fit_one(trials, settings, endpoint, usage="none")[1][
            "log_likelihood"
        ]
        categorical = fit_one(trials, settings, endpoint, usage="categorical")[1][
            "log_likelihood"
        ]
        for offset, (comparison, reference) in enumerate(
            [("any", baseline), ("nonlinear", likelihood)], 1
        ):
            degrees = trials.frequency.nunique() - offset
            statistic = 2 * (categorical - reference)
            tests.append(
                dict(
                    endpoint=endpoint,
                    comparison=comparison,
                    statistic=statistic,
                    df=degrees,
                    p=stats.chi2.sf(statistic, degrees),
                )
            )
    return pd.DataFrame(tests)
