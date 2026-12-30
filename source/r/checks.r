composition_predictions <- function(data, settings) {
  rows <- data$sets$capped |>
    filter(!is.na(frequency)) |>
    mutate(cluster = as.integer(factor(respondent_id))) |>
    arrange(cluster, topic)
  purrr::map_dfr(settings$targets, function(target) {
    rows$binary <- as.integer(rows$followup_category == target)
    model <- geepack::geeglm(binary ~ informative + topic + use_centered,
                             id = cluster, data = rows, family = binomial(),
                             corstr = "independence", std.err = "san.se")
    check(model$geese$error == 0, paste("Composition prediction failed for", target))
    purrr::map_dfr(0:1, function(level) {
      design <- model.matrix(~ informative + topic + use_centered, mutate(rows, informative = level))
      marginal <- function(beta) qlogis(mean(plogis(design %*% beta)))
      probability_ci(marginal, coef(model), vcov(model)) |>
        mutate(category = target, condition = c("Vague", "Accurate")[level + 1],
               panel = "B. Category composition")
    })
  })
}

reference_checks <- function(data, record, settings) {
  reference <- readr::read_csv("verification/checks.csv", show_col_types = FALSE)
  glmm <- filter(record$occurrence_glmm, method == "paper_21", term == "informative")
  disagree <- filter(glmm, category == "disagree")
  composition <- filter(record$followups$models, sample == "capped",
                        analysis == "composition", term == "informative")
  measures <- c(
    "raw participant rows" = data$initial,
    "final participant rows" = nrow(data$people),
    "trial rows" = nrow(data$trials),
    "accurate trials" = sum(data$trials$informative),
    "vague trials" = sum(data$trials$informative == 0),
    "follow-up selection count" = sum(data$trials$choice),
    "written follow-up trials" = sum(data$trials$attempted),
    "written messages" = nrow(data$sets$capped),
    "category model observations" = unique(glmm$count),
    "category model participants" = unique(glmm$people),
    "composition model messages" = unique(composition$count),
    "composition model participants" = unique(composition$people),
    "final occurrence models equal original 21-point fits" =
      as.numeric(setequal(glmm$category, settings$targets) && all(glmm$converged)),
    "Disagree random-slope SD" = disagree$slope_sd,
    "Disagree log likelihood" = disagree$log_likelihood,
    "combined behavioral plot data rows" = nrow(record$occurrence_predictions) +
      nrow(record$composition_predictions)
  )
  main <- c(trust = "trust", choice = "followup selection", attempted = "written followup")
  for (id in names(main)) {
    effect <- filter(record$terms, model == id, term == "informative")
    sizes <- filter(record$diagnostics, model == id)
    measures <- c(measures, setNames(c(sizes$trials, effect$estimate, effect$se),
                                    paste(main[[id]], c("observations", "b", "SE"))))
  }
  compare_effects <- function(labels, estimate, error, adjusted) {
    c(setNames(estimate, paste(labels, "b")), setNames(error, paste(labels, "SE")),
      setNames(log10(adjusted), paste(labels, "log10(FDR p)")))
  }
  for (kind in c("composition", "occurrence")) {
    fits <- if (kind == "composition") composition else glmm
    measures <- c(measures, compare_effects(paste(kind, fits$category),
                                            fits$coefficient, fits$se, fits$q))
  }
  labels <- c(trust.core = "trust moderator", choice.core = "followup moderator",
              attempted.core = "written moderator", trust.godspeed = "Godspeed trust",
              choice.godspeed = "Godspeed followup", trust.additional = "UCLA MAILS trust",
              choice.additional = "UCLA MAILS followup")
  effects <- filter(record$interactions, family %in% names(labels))
  measures <- c(measures, compare_effects(paste(labels[effects$family], effects$moderator),
                                         effects$estimate, effects$se, effects$q))
  check(!anyDuplicated(names(measures)) && setequal(reference$check, names(measures)) &&
          length(measures) == nrow(reference), "Incomplete or duplicate reference checks.")
  comparison <- reference |>
    transmute(check, author = actual, actual = unname(measures[check]), expected, tolerance,
              passed = is.finite(actual) & abs(actual - expected) <= tolerance)
  check(all(comparison$passed), paste("Reference mismatch in", paste(
    comparison$check[!comparison$passed], collapse = ", ")))
  comparison
}
