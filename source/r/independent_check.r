source("source/r/stability.r", local = TRUE)

run_independent_check <- function() {
  settings <- read_configuration()
  check(settings$metadata$reference, "Use reference settings for the independent-slope check.")
  target <- stability_targets() |> filter(category == "divert")
  check(nrow(target) == 1L, "Expected one flagged Divert interaction.")
  data <- prepare_analysis(settings)
  rows <- exploratory_rows(data, settings, target$moderator, target$outcome, target$category)
  fit <- GLMMadaptive::mixed_model(
    fixed = exploratory_formula(), random = ~ informative || respondent_id,
    data = rows, family = binomial(), nAGQ = 25L,
    control = strict_parameters()
  )
  fits <- stability_summary(target, "independent_25", fit)
  check(fits$min_hessian_eigenvalue > 0 && fits$random_corr == 0,
        "Inspect the independent-slope model before using the result.")
  print(fits, width = Inf)
  invisible(save_results(list(settings = settings$metadata, fits = fits), "independent"))
}

if (sys.nframe() == 0L) run_independent_check()
