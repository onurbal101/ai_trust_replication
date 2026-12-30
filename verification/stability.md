# Numerical stability of the exploratory interactions

## Reporting reference

Use the [manuscript values](../output/reference/tables/manuscript_values.csv) and [accepted primary estimates](../output/reference/tables/exploratory_interactions.csv). Version 1.3.0 replaces the earlier exploratory reference. The main paper models are unchanged.

| Run | Tests | Raw p below .05 | Adjusted p below .05 | Boundary flags |
| --- | ---: | ---: | ---: | ---: |
| Reference, 21 points | 77 | 8 | 0 | 12 |
| Sensitivity, 25 points | 77 | 8 | 0 | 11 |
| Simpler random effects, 25 points | 77 | 8 | 0 | 0 |

The [scenario table](../output/reference/tables/exploratory_scenarios.csv) has six rows per run. The [long table](../output/reference/tables/exploratory_models.csv) has 77. In these files, `tight_21` is the reference. `tight_25` changes the integration order. `simpler_25` also replaces 14 fits. All three reuse the same 35 GEEs. In total there are 119 distinct main fits and [14 alternatives](../output/reference/tables/exploratory_reduced.csv). The historical columns with `old_` or `v120_`, deltas and change indicators compare with version 1.2.0. The [agreement JSON](agreement.json) also checks decisions against the new reference. Blank fields indicate inapplicable or unavailable values.

All 42 log likelihoods increased at the same integration order. The largest absolute change between 21 and 25 points was 0.00051 in b and 0.00023 in adjusted p. At 21 points, five Disagree fits had small slope SDs and seven Divert fits had high random-effect correlations. Treat these variance components with caution.

The [attempt log](../output/reference/tables/exploratory_attempts.csv) contains 11 rejected attempts. Eight had nonpositive Hessians. Three failed with singular systems. All were Divert fits. Likeability and MAILS required retries at 21 points. Anthropomorphism and Intelligence required retries at 25 points. Use only accepted rows. The integration field is zero for GEEs.

## Fit protocol


All tests use a logistic model with the informative condition, one standardized moderator, their interaction, fixed topic effects and centred AI-use frequency. The reported b is the interaction on the log odds scale. Version 1.2.0 supplies starting covariance values and the baseline for comparison. Its archived [model specification](../source/r/exploratory.r) and [input checks](exploratory_input_check.csv) apply here. The data are pseudonymized and exclude message text.

- Submission is any attempted follow-up. Occurrence is at least one message of the specified type on an eligible trial. The 42 mixed models have participant-specific intercepts and slopes, independent for Disagree and correlated otherwise.
- We used GLMMadaptive, BFGS, no EM iterations, 25 initial quasi-Newton iterations, covariance scale 0.1, relative tolerance 1e-10 and 21 or 25 integration points per dimension. The initial fixed effects use package defaults. We rejected failed fits, nonpositive Hessians, invalid estimates and instability warnings. At 21 points we also rejected log likelihoods more than 1e-5 below the corresponding 21-point baseline.
- A retry uses ordinary logistic starting coefficients and the same covariance. The next retry uses package defaults for both. If needed, we then use the full coefficient and covariance estimates from a fresh version 1.2.0 fit. The last starting matrix uses variances 1.8 and 0.35 with covariance 0.65 where allowed. The last two steps were added when three starts failed. We kept the first passing result for each fit. No test of manuscript agreement enters the retry rule.
- The boundary indicators use random-effect SD below .05 or absolute correlation above .995. All 14 Disagree and Divert occurrence models also have simpler fits regardless of flag. The Disagree alternative uses lme4 with bobyqa. The Divert alternative uses GLMMadaptive with independent random effects.
- Composition compares one category with all other categories in the first two eligible submissions per trial. The 35 GEEs use geepack with working independence, participant-clustered sandwich standard errors, epsilon 1e-10 and a limit of 100 iterations.
- We recalculated two-sided Wald p values and applied Benjamini–Hochberg separately by outcome and group of measures. Godspeed has families of 5, 25 and 25. UCLA and MAILS have families of 2, 10 and 10. Adjusted p values are labelled q. Matching means a difference below .0005 from the printed number.
- The fitting checks followed inspection of the historical discrepancies. Do not describe them as preregistered. The original exploratory script was unavailable. Near-boundary estimates can remain sensitive to starting values or numerical libraries.


## Earlier checks retained for comparison

Version 1.2.0 used the package defaults and tested tighter controls on six selected fits. Its occurrence minima were .469 and .542. The [old comparison](v120/exploratory_comparison.csv) identified five flagged fits. The sixth set the UCLA and MAILS minimum. The [previous targeted results](v120/sensitivity_comparison.csv), [families](v120/sensitivity_families.csv), [version comparisons](exploratory_sensitivity.csv), [matched-environment checks](matched_environment.csv) and [failed start](correlated_start.json) document that investigation. One of 22 returned sensitivity fits failed the curvature check. A separate starting value failed before producing an estimate.

The [version 1.2.0 estimates](v120/exploratory_interactions.csv) supply the starting covariance and same-order likelihood comparison. We checked all archived fits against the authors’ subsequent reconstruction. The team’s original exploratory implementation was unavailable. Matching a rounded minimum does not establish the exact historical method.

To repeat the **historical** checks alone, use these commands from the project root with the locked R environment active. The [current workflow](../readme.md) covers the complete reference and the full sensitivity runs.

~~~sh
(
  set -eu
  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
  export TRUST_WORKERS=3
  export TRUST_RESULTS="output/runs/$(date -u +%Y%m%d_%H%M%S)_stability"
  mkdir -p output/runs
  mkdir "$TRUST_RESULTS"
  for file in stability rank_check intercept_check independent_check
  do
    Rscript --vanilla "source/r/$file.r"
  done
  python3 verification/targeted.py "$TRUST_RESULTS/comparison" --fits "$TRUST_RESULTS"
)
~~~

The comparison always uses the 77 version 1.2.0 estimates as its reference. The external author checks and the separate failed-start record are historical evidence. To investigate that additional start in isolation, run `Rscript --vanilla source/r/correlated_start.r`. On the reference computer this command exits with a singular-matrix error. No other step depends on it. A successful run on another system prints its estimates for comparison.
