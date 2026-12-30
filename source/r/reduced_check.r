source("source/r/full_check.r", local = TRUE)
source("source/r/intercept_check.r", local = TRUE)

reduced_fit <- function(inputs, i) {
  target <- inputs$reference[i, ]
  rows <- exploratory_rows(inputs$data, inputs$settings, target$moderator, target$outcome, target$category)
  if (target$category == "disagree") {
    return(intercept_check(target, inputs$data, inputs$settings) |>
             mutate(method = "intercept", points = 25L))
  }
  check(target$category == "divert", "This check only covers Disagree and Divert.")
  fit <- GLMMadaptive::mixed_model(
    fixed = exploratory_formula(), random = ~ informative || respondent_id,
    data = rows, family = binomial(), nAGQ = 25L, control = strict_parameters()
  )
  result <- stability_summary(target, "independent", fit)
  check(result$min_hessian_eigenvalue > 0 && result$random_corr == 0,
        "Invalid independent random-effects fit.")
  result
}
