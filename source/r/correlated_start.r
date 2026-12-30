source("source/r/stability.r", local = TRUE)

run_correlated_start <- function() {
  settings <- read_configuration()
  check(settings$metadata$reference, "Use the reference data for this diagnostic.")
  target <- stability_targets() |> filter(category == "divert")
  check(nrow(target) == 1L, "Expected one flagged Divert model.")
  data <- prepare_analysis(settings)
  rows <- exploratory_rows(data, settings, target$moderator, target$outcome, target$category)
  baseline <- exploratory_glmm(rows, target$category)
  check(isTRUE(baseline$converged), "Reference fit failed.")
  initial <- list(betas = unname(baseline$coefficients),
                  D = matrix(c(1.5, .45, .45, .36), nrow = 2L))
  fit <- strict_fit(rows, target$category, initial)
  print(stability_summary(target, "correlated_25", fit), width = Inf)
}

if (sys.nframe() == 0L) run_correlated_start()
