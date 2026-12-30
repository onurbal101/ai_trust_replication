source("source/r/stability.r", local = TRUE)

intercept_check <- function(target, data, settings) {
  rows <- exploratory_rows(data, settings, target$moderator, target$outcome, target$category)
  check(nrow(rows) == target$n, "Unexpected sample for the random-intercept check.")
  model <- lme4::glmer(
    update(exploratory_formula(), . ~ . + (1 | respondent_id)),
    data = rows, family = binomial(), nAGQ = 25L,
    control = lme4::glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 200000))
  )
  check(is.null(model@optinfo$conv$lme4$messages) && model@optinfo$conv$opt == 0 &&
          !lme4::isSingular(model), paste("Inspect the random-intercept fit for", target$moderator))
  term <- "informative:trait"
  estimate <- unname(lme4::fixef(model)[term])
  error <- unname(sqrt(diag(as.matrix(vcov(model))))[term])
  check(is.finite(estimate) && is.finite(error) && error > 0, "Invalid random-intercept estimate.")
  target |>
    select(family, moderator, outcome, category, n, participants) |>
    mutate(b = estimate, SE = error, p = 2 * pnorm(-abs(b / SE)), converged = TRUE)
}

run_intercept_check <- function() {
  settings <- read_configuration()
  check(settings$metadata$reference, "Use the release inputs and default settings for this audit.")
  targets <- stability_targets() |> filter(category == "disagree")
  data <- prepare_analysis(settings)
  fits <- bind_rows(lapply(seq_len(nrow(targets)), function(i) {
    intercept_check(targets[i, ], data, settings)
  }))
  print(fits, width = Inf)
  invisible(save_results(list(settings = settings$metadata, fits = fits), "intercept"))
}

if (sys.nframe() == 0L) run_intercept_check()
