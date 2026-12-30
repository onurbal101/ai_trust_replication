fit_occurrence <- function(rows, category, points = 21L, initial = NULL) {
  random <- if (category == "disagree") {
    ~ informative || respondent_id
  } else {
    ~ informative | respondent_id
  }
  fit <- GLMMadaptive::mixed_model(
    fixed = binary ~ informative + topic + use_centered,
    random = random, data = rows, family = binomial(), nAGQ = points,
    initial_values = initial
  )
  check(isTRUE(fit$converged) && min(eigen(fit$D, symmetric = TRUE)$values) > 0,
        paste("Unstable occurrence model for", category, "at", points, "points"))
  fit
}

occurrence_estimates <- function(fit, category, rows, method) {
  terms <- c("informative", "use_centered")
  estimates <- fit$coefficients[terms]
  errors <- sqrt(diag(vcov(fit, parm = "fixed-effects")))[terms]
  check(all(is.finite(estimates)) && all(is.finite(errors) & errors > 0),
        paste("Invalid coefficient or uncertainty for", category, method))
  tibble(
    method, category, term = terms, people = n_distinct(rows$respondent_id), count = nrow(rows),
    coefficient = unname(estimates), se = unname(errors), odds_ratio = exp(coefficient),
    lower = exp(coefficient - qnorm(.975) * se), upper = exp(coefficient + qnorm(.975) * se),
    p = 2 * pnorm(-abs(coefficient / se)), slope_sd = sqrt(fit$D[2, 2]),
    log_likelihood = as.numeric(logLik(fit)), converged = fit$converged
  )
}

fit_category <- function(rows, category, sensitivity = TRUE) {
  paper <- fit_occurrence(rows, category)
  results <- occurrence_estimates(paper, category, rows, "paper_21")
  if (sensitivity) {
    variances <- c(max(paper$D[1, 1], 0.5), 49)
    initial <- list(betas = unname(paper$coefficients),
                    D = if (category == "disagree") variances else diag(variances))
    results <- bind_rows(
      results,
      occurrence_estimates(fit_occurrence(rows, category, 11L), category, rows, "sensitivity_11"),
      occurrence_estimates(fit_occurrence(rows, category, 21L, initial), category, rows, "alternate_start_21")
    )
  }
  list(estimates = results, predictions = predict_occurrence(paper, category, rows))
}
probability_ci <- function(fun, theta, V) {

  estimate <- fun(theta)

  gradient <- numDeriv::grad(fun, theta)

  SE <- sqrt(
    as.numeric(t(gradient) %*% V %*% gradient)
  )

  tibble(
    probability = plogis(estimate),
    lower = plogis(estimate - 1.96 * SE),
    upper = plogis(estimate + 1.96 * SE)
  )
}






predict_occurrence <- function(model, category, category_data) {

  gh <- statmod::gauss.quad.prob(60, dist = "normal")
  beta <- model$coefficients
  D <- model$D
  n_beta <- length(beta)

  independent <- category == "disagree"


  if (independent) {

    theta_D <- log(diag(D))

  } else {

    U <- chol(D)
    diag(U) <- log(diag(U))

    theta_D <- U[upper.tri(U, diag = TRUE)]
  }

  theta <- c(unname(beta), theta_D)

  V <- vcov(model, parm = "all")

  stopifnot(nrow(V) == length(theta))

  purrr::map_dfr(c(0, 1), function(a) {

    newdata <- category_data %>%
      mutate(informative = a)

    X <- model.matrix(
      ~ informative + topic + use_centered,
      data = newdata
    )

    X <- X[, names(beta), drop = FALSE]


    marginal_logit <- function(par) {

      beta_new <- par[seq_len(n_beta)]
      D_par <- par[-seq_len(n_beta)]

      if (independent) {

        D_new <- diag(exp(D_par), nrow = 2)

      } else {

        U <- matrix(0, 2, 2)
        U[upper.tri(U, diag = TRUE)] <- D_par
        diag(U) <- exp(diag(U))

        D_new <- crossprod(U)
      }

      z <- c(1, a)

      random_sd <- sqrt(
        as.numeric(t(z) %*% D_new %*% z)
      )

      eta <- as.vector(X %*% beta_new)

      conditional_prob <- plogis(
        outer(eta, random_sd * gh$nodes, "+")
      )

      marginal_prob <- mean(
        conditional_prob %*% gh$weights
      )

      qlogis(marginal_prob)
    }

    probability_ci(marginal_logit, theta, V) %>%
      mutate(
        category = category,
        condition = if_else(
          a == 1, "Accurate", "Vague"
        ),
        panel = "A. Category occurrence"
      )
  })
}

prepare_occurrence <- function(trials, entries, category) {
  occurrence_data(trials, entries, category) |>
    filter(!is.na(frequency)) |>
    transmute(respondent_id = factor(respondent_id), informative, topic = factor(topic),
              use_centered, binary) |>
    arrange(respondent_id, topic)
}
paper_occurrence <- function(data, settings) {
  fit_one <- function(category) {
    rows <- prepare_occurrence(data$trials, data$sets$capped, category)
    key <- digest::digest(list(rows, category, body(fit_category), body(fit_occurrence),
      body(predict_occurrence), body(probability_ci), body(occurrence_estimates),
      getRversion(), packageVersion("GLMMadaptive")), algo = "sha256")
    cache <- Sys.getenv("TRUST_FIT_CACHE")
    path <- file.path(cache, paste0(key, ".rds"))
    if (nzchar(cache) && file.exists(path)) return(readRDS(path))
    message("Fitting the occurrence GLMM for ", category)
    result <- fit_category(rows, category)
    if (nzchar(cache)) saveRDS(result, path)
    result
  }
  workers <- as.integer(Sys.getenv("TRUST_WORKERS", "1"))
  check(workers %in% 1:5, "Set TRUST_WORKERS to an integer from 1 to 5.")
  if (.Platform$OS.type == "windows" || interactive()) workers <- 1L
  fits <- parallel::mclapply(settings$targets, fit_one, mc.cores = workers)
  for (result in fits) if (inherits(result, "try-error")) stop(as.character(result))
  check(all(vapply(fits, function(x) is.list(x) && !is.null(x$estimates), logical(1))),
        "Occurrence fit failed. Retry with TRUST_WORKERS=1 to see the failing category.")
  list(occurrence_glmm = bind_rows(lapply(fits, "[[", "estimates")) |>
         mutate(q = p.adjust(p, "BH"), .by = c(method, term)),
       occurrence_predictions = bind_rows(lapply(fits, "[[", "predictions")))
}
