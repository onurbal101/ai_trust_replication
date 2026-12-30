source("source/r/stability.r", local = TRUE)

audit_inputs <- function() {
  settings <- read_configuration()
  data <- prepare_analysis(settings)
  if (!settings$metadata$reference) {
    fits <- fit_exploratory_plan(exploratory_plan(settings), data, settings)
    reference <- finalize_exploratory(settings, fits)$interactions
    return(list(settings = settings, data = data, reference = reference))
  }
  reference <- readr::read_csv("verification/v120/exploratory_interactions.csv",
                               show_col_types = FALSE)
  plan <- exploratory_plan(settings)
  check(identical(as.data.frame(plan), as.data.frame(reference[names(plan)])),
        "Reference model order or specifications changed.")
  list(settings = settings, data = data, reference = reference)
}

covariance_start <- function(target) {
  sd <- c(target$intercept_SD, target$slope_SD)
  if (identical(target$category, "disagree")) return(list(D = sd^2))
  correlation <- matrix(c(1, target$random_corr, target$random_corr, 1), 2)
  list(D = outer(sd, sd) * correlation)
}

audit_fit <- function(inputs, i, points, initial = NULL) {
  target <- inputs$reference[i, ]
  rows <- exploratory_rows(inputs$data, inputs$settings, target$moderator, target$outcome, target$category)
  check(nrow(rows) == target$n && n_distinct(rows$respondent_id) == target$participants,
        paste("Sample changed at model", i))
  if (target$outcome == "category_composition") {
    formula <- exploratory_formula()
    fit <- geepack::geeglm(formula, id = cluster, data = rows, family = binomial(),
                           corstr = "independence", std.err = "san.se",
                           control = geepack::geese.control(epsilon = 1e-10, maxit = 100L))
    check(isTRUE(fit$geese$error == 0), "GEE failed to converge.")
    term <- "informative:trait"
    estimate <- unname(coef(fit)[term])
    error <- unname(sqrt(vcov(fit)[term, term]))
    check(is.finite(estimate) && is.finite(error) && error > 0, "Invalid GEE result.")
    return(target |> select(family, moderator, outcome, category, n, participants) |>
      mutate(method = "gee", points = NA_integer_, tolerance = 1e-10, b = estimate,
             SE = error, p = 2 * pnorm(-abs(b / SE)), converged = TRUE))
  }
  if (is.null(initial)) initial <- covariance_start(target)
  fit <- strict_fit(rows, target$category, initial, points)
  result <- stability_summary(target, paste0("tight_", points), fit)
  result
}
