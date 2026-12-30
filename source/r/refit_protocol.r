source("source/r/reduced_check.r", local = TRUE)

model_capture <- function(call) {
  notices <- character()
  result <- tryCatch(withCallingHandlers(call, warning = function(w) {
    notices <<- c(notices, conditionMessage(w))
    invokeRestart("muffleWarning")
  }), error = function(e) conditionMessage(e))
  list(result = result, warnings = unique(notices))
}

reason_for_review <- function(record, reference, points) {
  x <- record$result
  if (is.character(x)) return(x)
  if (x$method == "gee") return("")
  if (x$min_hessian_eigenvalue <= 0) return("nonpositive Hessian")
  if (points == 21L && x$log_lik < reference$log_lik - 1e-5) return("lower log likelihood")
  if (any(grepl("Hessian|unstable|singular|NaNs", record$warnings))) return("optimizer warning")
  ""
}

retry_model <- function(inputs, i, points, stage) {
  target <- inputs$reference[i, ]
  rows <- exploratory_rows(inputs$data, inputs$settings, target$moderator, target$outcome, target$category)
  initial <- covariance_start(target)
  if (stage == 1L) {
    initial$betas <- unname(coef(glm(exploratory_formula(), data = rows, family = binomial())))
  } else if (stage == 2L) {
    initial <- NULL
  } else if (stage == 3L) {
    baseline <- exploratory_glmm(rows, target$category)
    check(isTRUE(baseline$converged), "Could not reconstruct the baseline starting values.")
    initial <- list(betas = unname(baseline$coefficients),
                    D = if (identical(target$category, "disagree")) diag(baseline$D) else baseline$D)
  } else if (stage == 4L) {
    initial <- list(D = if (identical(target$category, "disagree")) c(1.8, .35) else
                      matrix(c(1.8, .65, .65, .35), 2))
  } else {
    stop("Unexpected retry index.")
  }
  model_capture({
    fit <- strict_fit(rows, target$category, initial, points)
    stability_summary(target, paste0("tight_", points), fit)
  })
}

model_attempts <- function(inputs, i, points, first) {
  attempts <- list(first)
  for (stage in 1:4) {
    if (inputs$reference$outcome[i] == "category_composition" ||
        !nzchar(reason_for_review(attempts[[stage]], inputs$reference[i, ], points))) break
    attempts[[stage + 1L]] <- retry_model(inputs, i, points, stage)
  }
  attempts
}

record_attempt <- function(reference, attempt, order, iteration) {
  valid <- is.data.frame(attempt$result)
  reason <- reason_for_review(attempt, reference, order)
  info <- if (valid) attempt$result else reference |> select(family, moderator, outcome, category, n, participants)
  info |>
    mutate(integration = if (reference$outcome == "category_composition") 0L else order,
           attempt = iteration, accepted = !nzchar(reason), reason = reason,
           notices = gsub("[[:space:]]+", " ", paste(.env$attempt$warnings, collapse = " | ")))
}

fit_index <- function(reference) {
  ids <- seq_len(nrow(reference))
  mixed <- ids[reference$outcome != "category_composition"]
  bind_rows(tibble(i = ids, order = 21L), tibble(i = mixed, order = 25L))
}

reduced_index <- function(reference) {
  which(reference$outcome == "category_occurrence" & reference$category %in% c("divert", "disagree"))
}

collect_attempts <- function(inputs, plan, results) {
  check(length(results) == nrow(plan), "Unexpected number of refit jobs.")
  bind_rows(lapply(seq_len(nrow(plan)), function(j) {
    attempts <- results[[j]]
    check(is.list(attempts) && length(attempts) > 0L, paste("Missing attempts for job", j))
    target <- inputs$reference[plan$i[j], ]
    bind_rows(lapply(seq_along(attempts), function(k) {
      record_attempt(target, attempts[[k]], plan$order[j], k)
    }))
  }))
}

adjust_refits <- function(reference, results, scenario) {
  keys <- c("family", "moderator", "outcome", "category")
  check(nrow(results) == nrow(reference) && !anyDuplicated(results[keys]) &&
          nrow(anti_join(reference, results, by = keys)) == 0L,
        paste("Missing, duplicate or rejected fits in", scenario, "Inspect the attempts table."))
  linked <- reference |>
    select(all_of(keys), n, participants, old_b = b, old_SE = SE, old_p = p,
           old_q = p_FDR, old_log_lik = log_lik) |>
    left_join(results, by = c(keys, "n", "participants"), relationship = "one-to-one")
  check(all(linked$converged) && all(is.finite(linked$b)) && all(linked$SE > 0) &&
          all(is.finite(linked$p)), paste("Sample or estimate mismatch in", scenario))
  linked |>
    mutate(scenario = scenario, z = b / SE, q = p.adjust(p, "BH"), .by = c(family, outcome)) |>
    mutate(delta_b = b - old_b, delta_SE = SE - old_SE, delta_p = p - old_p,
           delta_q = q - old_q, raw_change = (p < .05) != (old_p < .05),
           adjusted_change = (q < .05) != (old_q < .05),
           delta_log_lik_21 = if_else(points == 21L, log_lik - old_log_lik, NA_real_)) |>
    select(scenario, all_of(keys), method, n, participants, b, SE, z, p, q, old_b, old_SE, old_p,
           old_q, delta_b, delta_SE, delta_p, delta_q, raw_change, adjusted_change,
           converged, near_boundary, intercept_SD, slope_SD, random_corr, min_hessian_eigenvalue,
           log_lik, old_log_lik, delta_log_lik_21)
}

summarize_refits <- function(inputs, attempts, reduced) {
  ref <- inputs$reference
  valid <- filter(attempts, accepted)
  primary <- filter(valid, integration %in% c(0L, 21L))
  higher <- filter(valid, integration %in% c(0L, 25L))
  remaining <- filter(higher, outcome != "category_occurrence" | !category %in% c("disagree", "divert"))
  combined <- bind_rows(
    adjust_refits(ref, primary, "tight_21"),
    adjust_refits(ref, higher, "tight_25"),
    adjust_refits(ref, bind_rows(remaining, reduced), "simpler_25")
  )
  if (!inputs$settings$metadata$reference) {
    return(list(settings = inputs$settings$metadata, attempts = attempts, reduced = reduced,
                models = combined))
  }
  historical <- readr::read_csv("verification/manuscript_comparison.csv", show_col_types = FALSE) |>
    select(family, outcome, printed_minimum, author_min = minimum_p_FDR)
  families <- combined |>
    summarise(tests = n(), v120_min = min(old_q), minimum_q = min(q),
              raw_below_05 = sum(p < .05), adjusted_below_05 = sum(q < .05),
              raw_changes = sum(raw_change), adjusted_changes = sum(adjusted_change),
              near_boundaries = sum(near_boundary %in% TRUE), max_delta_b = max(abs(delta_b)),
              max_delta_q = max(abs(delta_q)), .by = c(scenario, family, outcome)) |>
    left_join(historical, by = c("family", "outcome"), relationship = "many-to-one") |>
    mutate(matches_printed = abs(minimum_q - printed_minimum) < .0005)
  check(!anyNA(families), "Missing historical comparison data.")
  list(settings = inputs$settings$metadata, attempts = attempts, reduced = reduced,
       models = combined, scenarios = families)
}

reference_tables <- function(settings, attempts) {
  primary <- attempts |>
    filter(accepted, integration %in% c(0L, 21L)) |>
    mutate(z = b / SE) |>
    select(family, moderator, outcome, category, n, participants, b, SE, z, p,
           converged, intercept_SD, slope_SD, random_corr, near_boundary, log_lik)
  check(all(is.finite(primary$b)) && all(is.finite(primary$SE)) && all(primary$SE > 0),
        "Reference fits have invalid coefficients or standard errors.")
  finalize_exploratory(settings, primary)
}

save_exploratory <- function(inputs, attempts, reduced = NULL) {
  result <- reference_tables(inputs$settings, attempts)
  if (!is.null(reduced)) {
    audit <- summarize_refits(inputs, attempts, reduced)
    check(identical(result$interactions$p_FDR, filter(audit$models, scenario == "tight_21")$q),
          "Inconsistent adjustments across outputs.")
    result <- c(result, audit[setdiff(names(audit), "settings")])
  } else {
    result$attempts <- attempts
  }
  paths <- save_results(result, "exploratory")
  message("Saved ", nrow(result$interactions), " exploratory models in ", dirname(paths[[1]]))
  invisible(paths)
}

run_exploratory <- function(sensitivity = FALSE) {
  inputs <- audit_inputs()
  plan <- fit_index(inputs$reference)
  if (!sensitivity) plan <- filter(plan, order == 21L)
  workers <- as.integer(Sys.getenv("TRUST_WORKERS", "1"))
  check(workers %in% 1:6, "Set TRUST_WORKERS to an integer from 1 to 6.")
  if (.Platform$OS.type == "windows" || interactive()) workers <- 1L
  run_jobs <- function(index, fun) {
    output <- parallel::mclapply(index, fun, mc.cores = workers,
                                 mc.preschedule = FALSE, mc.set.seed = FALSE)
    check(!any(vapply(output, inherits, logical(1), "try-error")), "Worker error. Retry with TRUST_WORKERS=1.")
    output
  }
  fits <- run_jobs(seq_len(nrow(plan)), function(j) {
    i <- plan$i[j]
    points <- plan$order[j]
    message("Job ", j, " of ", nrow(plan), " / model ", i)
    first <- model_capture(audit_fit(inputs, i, points))
    model_attempts(inputs, i, points, first)
  })
  attempts <- collect_attempts(inputs, plan, fits)
  if (sum(attempts$accepted) != nrow(plan)) {
    paths <- save_results(list(settings = inputs$settings$metadata, attempts = attempts), "diagnostic")
    stop("Unresolved fits. Inspect ", paths[[1]], call. = FALSE)
  }
  reduced <- if (sensitivity) {
    bind_rows(run_jobs(reduced_index(inputs$reference), function(i) reduced_fit(inputs, i)))
  }
  save_exploratory(inputs, attempts, reduced)
}
