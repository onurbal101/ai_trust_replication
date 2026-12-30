source("source/r/stability.r", local = TRUE)

rank_target <- function() {
  rows <- readr::read_csv("verification/v120/exploratory_comparison.csv", show_col_types = FALSE)
  candidates <- rows |>
    filter(family == "UCLA_MAILS", outcome == "category_occurrence") |>
    arrange(refit_p) |>
    mutate(rank = row_number(), candidate = refit_p * n() / rank)
  target <- slice_min(candidates, candidate, n = 1)
  check(nrow(target) == 1 && abs(target$candidate - min(candidates$refit_p_FDR)) < 1e-10,
        "Cannot identify a unique rank for the additional occurrence check.")
  target
}

rank_fit <- function(target, data, settings, points) {
  rows <- exploratory_rows(data, settings, target$moderator, target$outcome, target$category)
  check(nrow(rows) == target$n && target$category != "disagree", "Check the rank model sample and covariance.")
  deviations <- c(target$refit_intercept_SD, target$refit_slope_SD)
  correlation <- matrix(c(1, target$refit_random_corr, target$refit_random_corr, 1), 2)
  initial <- list(D = outer(deviations, deviations) * correlation)
  fit <- strict_fit(rows, target$category, initial, points)
  stability_summary(target, paste0("rank_", points), fit)
}

run_rank_check <- function() {
  settings <- read_configuration()
  check(settings$metadata$reference, "Only use the reference data for the rank check.")
  target <- rank_target()
  data <- prepare_analysis(settings)
  workers <- if (.Platform$OS.type == "windows" || interactive()) 1L else 2L
  results <- parallel::mclapply(c(21L, 25L), function(points) {
    rank_fit(target, data, settings, points)
  }, mc.cores = workers, mc.set.seed = FALSE)
  check(all(vapply(results, is.data.frame, logical(1))), "Rank check failed. Inspect the optimizer diagnostics.")
  fits <- bind_rows(results)
  print(fits, width = Inf)
  invisible(save_results(list(settings = settings$metadata, fits = fits), "rank"))
}

if (sys.nframe() == 0L) run_rank_check()
