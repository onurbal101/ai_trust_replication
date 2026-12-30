source("trust.r", local = TRUE)

exploratory_rows <- function(data, settings, moderator, outcome, category) {
  rows <- switch(outcome,
    written_followup = mutate(data$trials, binary = attempted),
    category_occurrence = occurrence_data(data$trials, data$sets$capped, category),
    category_composition = mutate(data$sets$capped, binary = as.integer(followup_category == category))
  )
  score <- paste0(settings$moderators[[moderator]], "_standardized")
  rows |>
    transmute(respondent_id = factor(respondent_id), informative, topic = factor(topic),
              use_centered, trait = .data[[score]], binary) |>
    drop_na() |>
    arrange(respondent_id, topic) |>
    mutate(cluster = as.integer(respondent_id))
}

exploratory_formula <- function() binary ~ informative * trait + topic + use_centered

exploratory_glmm <- function(rows, category, points = 21L, initial = NULL, control = list()) {
  random <- if (identical(category, "disagree")) ~ informative || respondent_id else ~ informative | respondent_id
  GLMMadaptive::mixed_model(
    fixed = exploratory_formula(), random = random, data = rows,
    family = binomial(), nAGQ = points, initial_values = initial, control = control
  )
}

fit_exploratory <- function(data, settings, moderator, outcome, category) {
  rows <- exploratory_rows(data, settings, moderator, outcome, category)
  formula <- exploratory_formula()
  term <- "informative:trait"
  if (outcome == "category_composition") {
    fit <- geepack::geeglm(formula, id = cluster, data = rows, family = binomial(),
                           corstr = "independence", std.err = "san.se")
    check(fit$geese$error == 0, paste("Exploratory GEE failed for", moderator, category))
    estimate <- coef(fit)[term]
    error <- sqrt(diag(vcov(fit)))[term]
    intercept_sd <- slope_sd <- correlation <- likelihood <- NA_real_
    near_boundary <- NA
  } else {
    fit <- exploratory_glmm(rows, category)
    check(isTRUE(fit$converged), paste("Exploratory GLMM failed for", moderator, category))
    estimate <- fit$coefficients[term]
    error <- sqrt(diag(vcov(fit, parm = "fixed-effects")))[term]
    intercept_sd <- sqrt(fit$D[1, 1])
    slope_sd <- sqrt(fit$D[2, 2])
    correlation <- cov2cor(fit$D)[1, 2]
    likelihood <- as.numeric(logLik(fit))
    near_boundary <- intercept_sd < .05 || slope_sd < .05 || abs(correlation) > .995
  }
  check(is.finite(estimate) && is.finite(error) && error > 0, "Invalid exploratory estimate.")
  tibble(n = nrow(rows), participants = n_distinct(rows$respondent_id), b = unname(estimate),
         SE = unname(error), z = b / SE, p = 2 * pnorm(-abs(z)), converged = TRUE,
         intercept_SD = intercept_sd, slope_SD = slope_sd, random_corr = correlation,
         near_boundary, log_lik = likelihood)
}

exploratory_plan <- function(settings) {
  families <- bind_rows(
    tibble(family = "Godspeed", moderator = settings$families$godspeed),
    tibble(family = "UCLA_MAILS", moderator = settings$families$additional)
  )
  outcomes <- bind_rows(
    tibble(outcome = "written_followup", category = NA_character_),
    expand_grid(outcome = c("category_occurrence", "category_composition"),
                category = settings$targets)
  )
  plan <- cross_join(families, outcomes)
  check(nrow(plan) > 0 && !anyDuplicated(plan), "Empty or duplicate exploratory model definitions.")
  plan
}

fit_exploratory_plan <- function(plan, data, settings) {
  workers <- suppressWarnings(as.integer(Sys.getenv("TRUST_WORKERS", "1")))
  check(workers %in% 1:6, "Set TRUST_WORKERS to an integer from 1 to 6 for exploratory fits.")
  if (.Platform$OS.type == "windows" || interactive()) workers <- 1L
  fit_one <- function(i) {
    row <- plan[i, ]
    label <- paste(na.omit(unlist(row)), collapse = " / ")
    message(i, " of ", nrow(plan), "  ", label)
    result <- tryCatch(
      fit_exploratory(data, settings, row$moderator, row$outcome, row$category),
      error = function(e) stop(label, " failed. ", conditionMessage(e), call. = FALSE)
    )
    bind_cols(row, result)
  }
  fits <- parallel::mclapply(seq_len(nrow(plan)), fit_one, mc.cores = workers,
                             mc.preschedule = FALSE, mc.set.seed = FALSE)
  valid <- vapply(fits, function(x) is.data.frame(x) && nrow(x) == 1L, logical(1))
  check(all(valid), paste("Missing or failed model rows", paste(which(!valid), collapse = ", "),
                          "Retry with TRUST_WORKERS=1 to see the first error."))
  bind_rows(fits)
}

finalize_exploratory <- function(settings, fits) {
  plan <- exploratory_plan(settings)
  keys <- names(plan)
  check(!anyDuplicated(fits[keys]) && nrow(plan) == nrow(fits) &&
          nrow(anti_join(plan, fits, by = keys)) == 0,
        "The fitted models do not match the exploratory analysis plan.")
  results <- left_join(plan, fits, by = keys, relationship = "one-to-one") |>
    mutate(p_FDR = p.adjust(p, "BH"), .by = c(family, outcome))
  check(all(results$converged) && all(is.finite(results$p_FDR)) &&
          all(is.finite(results$z)), "Incomplete exploratory fits. Check all model diagnostics.")
  summary <- summarise(results, n_tests = n(), minimum_p_FDR = min(p_FDR),
                       maximum_p_FDR = max(p_FDR), raw_below_05 = sum(p < .05),
                       adjusted_below_05 = sum(p_FDR < .05), all_converged = all(converged),
                       near_boundary_count = sum(near_boundary %in% TRUE), .by = c(family, outcome))
  list(settings = settings$metadata, interactions = results, families = summary)
}
