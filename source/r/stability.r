source("source/r/exploratory_models.r", local = TRUE)

stability_targets <- function() {
  rows <- readr::read_csv("verification/v120/exploratory_comparison.csv", show_col_types = FALSE)
  targets <- rows |> filter(!is.na(outside_tolerance))
  check(nrow(targets) > 0 && all(targets$outcome == "category_occurrence"),
        "Expected at least one flagged category occurrence model.")
  targets
}

strict_parameters <- function() {
  list(iter_EM = 0L, tol1 = 1e-6, tol2 = 1e-7, tol3 = 1e-10,
       iter_qN = 25L, parscale_D = 0.1)
}

strict_fit <- function(rows, category, initial, points = 25L) {
  exploratory_glmm(rows, category, points, initial, strict_parameters())
}

alternate_start <- function(betas, category) {
  variances <- c(2, 4)
  list(betas = unname(betas), D = if (category == "disagree") variances else diag(variances))
}

stability_summary <- function(target, method, fit) {
  check(isTRUE(fit$converged), paste("Failed fit", target$moderator, target$category, method))
  term <- "informative:trait"
  estimate <- unname(fit$coefficients[term])
  error <- unname(sqrt(vcov(fit, parm = "fixed-effects")[term, term]))
  deviations <- sqrt(diag(fit$D))
  correlation <- cov2cor(fit$D)[1, 2]
  likelihood <- as.numeric(logLik(fit))
  curvature <- min(eigen(fit$Hessian, symmetric = TRUE, only.values = TRUE)$values)
  check(all(is.finite(c(estimate, error, deviations, correlation, likelihood, curvature))) &&
          error > 0 && min(deviations) > 0, paste("Invalid fit", target$moderator, method))
  if (curvature <= 0) {
    warning("Diagnostic only. Nonpositive Hessian for ", target$moderator, " / ", target$category, " / ", method)
  }
  target |>
    select(family, moderator, outcome, category, n, participants) |>
    mutate(method = method, points = fit$control$nAGQ, tolerance = fit$control$tol3,
           b = estimate, SE = error, p = 2 * pnorm(-abs(b / SE)), log_lik = likelihood,
           intercept_SD = unname(deviations[1]), slope_SD = unname(deviations[2]),
           random_corr = correlation, min_hessian_eigenvalue = curvature, converged = TRUE,
           near_boundary = min(deviations) < .05 || abs(correlation) > .995)
}

refit_target <- function(target, data, settings) {
  category <- target$category
  rows <- exploratory_rows(data, settings, target$moderator, target$outcome, category)
  check(nrow(rows) == target$n && n_distinct(rows$respondent_id) == target$participants,
        "The sample differs from the reference. Check the settings and data.")
  message("Stability checks for ", target$moderator, " / ", category)
  baseline <- exploratory_glmm(rows, category)
  check(isTRUE(baseline$converged), "The 21-point reference fit failed.")
  start <- list(betas = unname(baseline$coefficients),
                D = if (category == "disagree") diag(baseline$D) else baseline$D)
  fits <- list(tight_21 = strict_fit(rows, category, start, 21L),
               tight_25 = strict_fit(rows, category, start),
               alternate_25 = strict_fit(rows, category, alternate_start(start$betas, category)))
  bind_rows(lapply(names(fits), function(method) stability_summary(target, method, fits[[method]])))
}

run_stability <- function() {
  settings <- read_configuration()
  check(settings$metadata$reference, "Use the release inputs and default settings for this audit.")
  targets <- stability_targets()
  data <- prepare_analysis(settings)
  workers <- suppressWarnings(as.integer(Sys.getenv("TRUST_WORKERS", "1")))
  check(workers %in% 1:5, "Use 1 through 5 workers for stability checks.")
  if (.Platform$OS.type == "windows" || interactive()) workers <- 1L
  fits <- parallel::mclapply(seq_len(nrow(targets)), function(i) {
    refit_target(targets[i, ], data, settings)
  }, mc.cores = workers, mc.set.seed = FALSE)
  check(all(vapply(fits, function(x) is.data.frame(x) && nrow(x) == 3L, logical(1))),
        "A stability check failed. Run with TRUST_WORKERS=1 to identify the error.")
  paths <- save_results(list(settings = settings$metadata, fits = bind_rows(fits)), "stability")
  message("Saved stability checks in ", dirname(paths[[1]]))
}

if (sys.nframe() == 0L) run_stability()
