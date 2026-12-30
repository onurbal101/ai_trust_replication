suppressPackageStartupMessages({
  library(dplyr)
  library(tidyr)
})

check <- function(condition, message) {
  if (!isTRUE(condition)) stop(message, call. = FALSE)
}

file_sha256 <- function(path) {
  check(file.exists(path), paste("Missing file", path, "Check TRUST_DATA and TRUST_SETTINGS."))
  digest::digest(file = path, algo = "sha256")
}

read_configuration <- function() {
  config_path <- Sys.getenv("TRUST_SETTINGS", "settings.json")
  config <- jsonlite::read_json(config_path, simplifyVector = FALSE)
  check(!anyDuplicated(names(config)), "Duplicate settings field.")
  expected <- c("files", "sha256", "failed_checks_to_exclude", "exclude_ids")
  check(identical(sort(names(config)), sort(expected)), "Check settings.json keys against readme.md")
  threshold <- config$failed_checks_to_exclude
  check(is.integer(threshold) && threshold %in% 1:4, "Set failed_checks_to_exclude to an integer from 1 to 4")
  ids <- config$exclude_ids
  check(is.list(ids) && is.null(names(ids)) && !anyDuplicated(ids) &&
          all(vapply(ids, function(id) is.character(id) && nzchar(trimws(id)), logical(1))),
        "exclude_ids must be an array of unique nonempty strings")
  roles <- c("people", "coding")
  check(identical(sort(names(config$files)), sort(roles)) &&
          identical(sort(names(config$sha256)), sort(roles)),
        "Specify a filename and SHA-256 for each input role")
  paths <- lapply(setNames(roles, roles), function(role) {
    name <- config$files[[role]]
    check(is.character(name) && basename(name) == name, paste("Use a plain filename for", role))
    path <- file.path(Sys.getenv("TRUST_DATA", "input"), name)
    check(identical(file_sha256(path), config$sha256[[role]]),
          paste("SHA-256 mismatch for", role, "Check the file version before updating settings.json"))
    path
  })
  check(!anyDuplicated(normalizePath(unlist(paths))), "Two input roles point to the same file")
  hashes <- list(settings.json = file_sha256(config_path), design.json = file_sha256("input/design.json"),
                 scales.json = file_sha256("input/scales.json"))
  metadata <- list(config_sha256 = hashes$settings.json, design_sha256 = hashes$design.json,
                   scales_sha256 = hashes$scales.json, include_coding = TRUE,
                   failed_checks_to_exclude = threshold, extra_exclusions = length(ids),
                   reference = identical(hashes, jsonlite::read_json("verification/reference-settings.json")))
  design <- jsonlite::read_json("input/design.json", simplifyVector = TRUE)
  check(length(design$topics) == length(design$topic_labels) && !anyDuplicated(design$topics) &&
          !anyDuplicated(design$topic_labels) && length(design$topics) %% 2 == 0,
        "Expected distinct paired topic IDs and topic labels")
  check(identical(sort(unname(unlist(design$families))), sort(names(design$moderators))),
        "Every moderator must belong to exactly one test family")
  c(config, design, list(include_coding = TRUE, paths = paths, metadata = metadata))
}

read_study <- function(settings) {
  participants <- readr::read_csv(settings$paths$people, show_col_types = FALSE,
    col_types = readr::cols(respondent_id = readr::col_character()))
  messages <- readr::read_csv(settings$paths$coding, show_col_types = FALSE,
    col_types = readr::cols(participant_id = readr::col_character(), exchange_completed = readr::col_integer()))
  check(nrow(readr::problems(participants)) == 0 && nrow(readr::problems(messages)) == 0,
        "CSV parsing failed. Check column types and delimiters.")
  checks <- select(participants, matches("^attention_check__.*__passed$"))
  check(ncol(checks) == 3 && all(vapply(checks, is.logical, logical(1))) && !anyNA(checks),
        "Supply three complete Boolean attention checks.")
  check(!anyNA(participants$respondent_id) && !anyDuplicated(participants$respondent_id),
        "Missing or duplicate respondent_id in participant export.")
  check(all(vapply(participants[c("is_submitted","is_partial","excluded_from_analysis")],
                   is.logical, logical(1))) && all(participants$is_submitted & !participants$is_partial &
          !participants$excluded_from_analysis),
        "Participant export includes ineligible records.")
  lookup <- setNames(settings$topics, settings$topic_labels)
  check(all(messages$participant_id %in% participants$respondent_id) &&
          all(messages$condition %in% c("informative", "vague")) &&
          all(messages$item %in% names(lookup)) && all(messages$followup_category %in% settings$categories) &&
          !anyNA(messages$index) && !anyDuplicated(messages$index) &&
          !anyDuplicated(messages[c("participant_id", "item", "follow_up_index")]),
        "Invalid follow-up ID, category, topic, sequence or condition.")
  messages <- messages |>
    mutate(respondent_id = participant_id, topic = unname(lookup[item]),
           condition = if_else(condition == "informative", "accurate", "vague"))
  blank <- messages$followup_category == "abstain"
  check(all(is.na(messages$exchange_completed) == blank) &&
          all(messages$exchange_completed[!blank] %in% 0:1) &&
          all(messages$follow_up_index >= 1 & messages$follow_up_index == floor(messages$follow_up_index)),
        "Check exchange completion and follow-up positions.")
  check(all(unlist(settings$exclude_ids) %in% participants$respondent_id),
        "Unknown participant in exclude_ids. Check IDs against the export.")
  retained <- participants |>
    mutate(failures = rowSums(!checks)) |>
    filter(failures < settings$failed_checks_to_exclude,
           !respondent_id %in% unlist(settings$exclude_ids))
  check(nrow(retained) > 0, "No participants remain after exclusions.")
  check(all(na.omit(retained$item__usage_frequency) %in% 1:5), "Invalid AI-use frequency.")
  list(people = retained, messages = messages, initial = nrow(participants))
}

raw_alpha <- function(items) {
  covariance <- cov(items[complete.cases(items), , drop = FALSE])
  check(all(is.finite(covariance)) && sum(covariance) > 0, "Cannot estimate alpha. Check missing or constant items.")
  count <- ncol(items)
  count / (count - 1) * (1 - sum(diag(covariance)) / sum(covariance))
}

score_study <- function(people, definitions) {
  scores <- transmute(people, respondent_id, frequency = item__usage_frequency)
  summaries <- list()
  for (key in names(definitions)) {
    definition <- definitions[[key]]
    items <- people[paste0("item__", definition$items)]
    if (key == "crt") {
      match_key <- function(answers) {
        as.data.frame(Map(function(item, answer) as.numeric(item == answer), items, answers))
      }
      scores$intuitive <- rowSums(match_key(definition$intuitive))
      items <- match_key(definition$correct)
      expected <- people[paste0("crt__", definition$items, "__correct")]
      score <- rowSums(items)
    } else {
      expected <- if (definition$verify_items) people[paste0("scored__", definition$items)]
      for (position in definition$reverse) {
        items[[position]] <- definition$low + definition$high - items[[position]]
      }
      check(all(na.omit(as.vector(as.matrix(items))) %in% definition$low:definition$high),
            paste("Out-of-range item in", key))
      score <- rowMeans(items, na.rm = key == "loneliness")
    }
    valid <- !is.na(score)
    if (definition$verify_items) {
      check(identical(unname(is.na(as.matrix(items))), unname(is.na(as.matrix(expected)))) &&
              all(as.matrix(items) == as.matrix(expected), na.rm = TRUE), paste("Item key mismatch for", key))
    }
    if (!is.null(definition$column)) {
      reference <- people[[definition$column]]
      complete <- complete.cases(items)
      check(length(reference) == nrow(people) && any(complete) &&
              all(abs(score[complete] - reference[complete]) < 1e-8), paste("Scale mismatch for", key))
    }
    scores[[key]] <- score
    summaries[[key]] <- tibble(
      measure = key, n = sum(valid), mean = mean(score[valid]), sd = sd(score[valid]),
      alpha_n = sum(complete.cases(items)), alpha = raw_alpha(items)
    )
  }
  list(scores = scores, scales = bind_rows(summaries))
}

build_trials <- function(study, scores, settings) {
  check(n_distinct(scores$frequency, na.rm = TRUE) >= 3,
        "Nonlinear frequency tests require at least three observed levels.")
  for (name in unlist(settings$moderators)) {
    check(sd(scores[[name]], na.rm = TRUE) > 0, paste("Missing or constant moderator", name))
  }
  participants <- scores |>
    mutate(use_centered = frequency - mean(frequency, na.rm = TRUE),
           across(all_of(unname(unlist(settings$moderators))),
                  ~ as.numeric(scale(.x)), .names = "{.col}_standardized"))
  trials <- study$people |>
    select(respondent_id, starts_with("chat__topic__")) |>
    pivot_longer(-respondent_id, names_to = c("topic", ".value"),
                 names_pattern = "^chat__topic__(.+)__(.+)$") |>
    mutate(topic = factor(topic, levels = settings$topics),
           informative = as.integer(condition == "accurate"),
           choice = as.integer(follow_up == "yes"), trust = rating)
  check(all(trials$visited) && all(trials$condition %in% c("accurate", "vague")) &&
    all(trials$rating %in% 1:5) && all(trials$follow_up %in% c("yes", "no")) &&
    !anyNA(trials$topic) && all(table(trials$respondent_id, trials$topic) == 1) &&
    all(table(trials$respondent_id, trials$condition) == length(settings$topics) / 2),
    "Each participant needs one visited trial per topic, equal conditions, ratings 1 to 5 and yes/no choices."
  )
  keys <- c("respondent_id", "topic", "condition")
  codes <- filter(study$messages, respondent_id %in% participants$respondent_id)
  check(!nrow(anti_join(codes, trials, by = keys)), "Coded condition differs from participant table.")
  counts <- codes |>
    summarise(attempts = sum(followup_category != "abstain"),
              completed = sum(exchange_completed, na.rm = TRUE), entries = n(),
              last = max(follow_up_index), .by = all_of(keys))
  check(all(counts$last == counts$entries) &&
          all(counts$entries == pmax(counts$attempts, 1)), "Invalid coded sequence or blank attempt.")
  data <- trials |>
    left_join(select(counts, -entries, -last), by = keys, relationship = "one-to-one") |>
    mutate(across(c(attempts, completed), ~ replace_na(.x, 0L)),
           written = as.integer(completed > 0), attempted = as.integer(attempts > 0),
           topic = factor(topic, levels = settings$topics)) |>
    left_join(participants, by = "respondent_id", relationship = "many-to-one") |>
    arrange(respondent_id, topic)
  check(all(data$completed <= settings$attempt_cap) && all(data$attempted <= data$choice) && nrow(counts) == sum(data$choice),
        "Check completion limits and messages without a Yes choice.")
  data
}

describe_trials <- function(trials, settings) {
  trials |>
    summarise(trials = n(), trust_sd = sd(trust), trust = mean(trust), yes = sum(choice),
              choice_rate = mean(choice), attempted = sum(attempted), written = sum(written),
              attempted_rate = attempted / trials, written_rate = written / trials, capped_attempts = sum(pmin(attempts, settings$attempt_cap)),
              attempts = sum(attempts), completed = sum(completed),
              yes_without_completion = yes - written, .by = condition) |>
    arrange(condition)
}

participant_means <- function(trials) {
  trials |>
    summarise(across(c(trust, choice, written, completed), mean),
              .by = c(respondent_id, condition)) |>
    pivot_wider(names_from = condition, values_from = c(trust, choice, written, completed)) |>
    mutate(trust_gap = trust_accurate - trust_vague)
}

correlate_scores <- function(participant_data, settings) {
  combinations <- expand_grid(
    measure = settings$correlates,
    outcome = c("trust_accurate", "trust_vague", "choice_accurate", "choice_vague", "trust_gap")
  )
  purrr::pmap_dfr(combinations, function(measure, outcome) {
    predictor <- participant_data[[measure]]
    response <- participant_data[[outcome]]
    test <- cor.test(predictor, response)
    tibble(measure, outcome, n = sum(complete.cases(predictor, response)),
           r = unname(test$estimate), lower = test$conf.int[1], upper = test$conf.int[2],
           p = test$p.value)
  }) |>
    mutate(family = if_else(outcome == "trust_gap", "gaps", measure)) |>
    mutate(q = p.adjust(p, "BH"), .by = family)
}

model_plan <- function(settings) {
  core <- settings$families$core
  bind_rows(
    expand_grid(endpoint = c("trust", "choice"), moderator = c("none", names(settings$moderators))),
    expand_grid(endpoint = c("choice_intercept", "written"), moderator = c("none", core)),
    expand_grid(endpoint = "attempted", moderator = c("none", core))
  ) |>
    mutate(model = if_else(moderator == "none", endpoint, paste(endpoint, moderator, sep = ".")))
}

fit_trial_model <- function(trials, endpoint, moderator, settings, usage = "use_centered") {
  response <- sub("_intercept$", "", endpoint)
  random_effects <- if (endpoint == "choice_intercept") {
    "(1 | respondent_id)"
  } else {
    "(1 + informative | respondent_id)"
  }
  effect <- "informative"
  if (moderator != "none") {
    score_name <- paste0(settings$moderators[[moderator]], "_standardized")
    trials$trait <- trials[[score_name]]
    effect <- "informative * trait"
  }
  formula <- reformulate(c(effect, "topic", usage, random_effects), response)
  fit <- if (response == "trust") {
    lmerTest::lmer(formula, data = trials, REML = FALSE)
  } else {
    lme4::glmer(
      formula, data = trials, family = binomial(),
      control = lme4::glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 200000))
    )
  }
  check(fit@optinfo$conv$opt == 0 && is.null(fit@optinfo$conv$lme4$messages) &&
          !lme4::isSingular(fit) && is.null(attr(lme4::getME(fit, "X"), "col.dropped")),
        paste("Unstable or rank-deficient fit for", endpoint, moderator, usage,
              "Inspect sparse cells, predictor variance and exclusions."))
  fit
}

describe_model <- function(fit, model) {
  estimates <- coef(summary(fit))
  statistics <- tibble(
    model, term = rownames(estimates), estimate = estimates[, 1], se = estimates[, 2],
    p = estimates[, ncol(estimates)], lower = estimate - qnorm(.975) * se,
    upper = estimate + qnorm(.975) * se
  )
  diagnostics <- tibble(
    model, people = n_distinct(model.frame(fit)$respondent_id), trials = nobs(fit),
    log_likelihood = as.numeric(logLik(fit)), aic = AIC(fit),
    converged = fit@optinfo$conv$opt == 0 && is.null(fit@optinfo$conv$lme4$messages),
    singular = lme4::isSingular(fit)
  )
  slopes <- NULL
  if ("trait" %in% statistics$term) {
    contrast <- matrix(0, nrow = 2, ncol = nrow(statistics))
    contrast[, match("trait", statistics$term)] <- 1
    contrast[2, match("informative:trait", statistics$term)] <- 1
    slopes <- tibble(
      model, condition = c("vague", "accurate"),
      estimate = drop(contrast %*% statistics$estimate),
      se = sqrt(diag(contrast %*% as.matrix(vcov(fit)) %*% t(contrast))),
      lower = estimate - qnorm(.975) * se, upper = estimate + qnorm(.975) * se
    )
  }
  list(terms = statistics, diagnostics = diagnostics, slopes = slopes)
}

adjust_interactions <- function(terms, plan, settings) {
  family_lookup <- stack(settings$families)
  terms |>
    filter(term == "informative:trait") |>
    left_join(plan, by = "model") |>
    left_join(family_lookup, by = c("moderator" = "values")) |>
    mutate(family = if_else(ind == "intuitive", "intuitive", paste(endpoint, ind, sep = "."))) |>
    mutate(q = p.adjust(p, method = "BH"), .by = family) |>
    select(-ind)
}

fit_models <- function(trials, settings) {
  plan <- model_plan(settings)
  results <- purrr::pmap(plan, function(endpoint, moderator, model) {
    fit <- fit_trial_model(trials, endpoint, moderator, settings)
    describe_model(fit, model)
  })
  terms <- bind_rows(lapply(results, "[[", "terms"))
  list(terms = terms, diagnostics = bind_rows(lapply(results, "[[", "diagnostics")),
       slopes = bind_rows(lapply(results, "[[", "slopes")),
       interactions = adjust_interactions(terms, plan, settings))
}

test_frequency <- function(trials, models, settings) {
  purrr::map_dfr(c("trust", "choice"), function(endpoint) {
    complete <- filter(trials, !is.na(frequency))
    baseline <- fit_trial_model(complete, endpoint, "none", settings, NULL)
    categorical <- fit_trial_model(complete, endpoint, "none", settings, "factor(frequency)")
    linear <- models$diagnostics$log_likelihood[models$diagnostics$model == endpoint]
    degrees <- n_distinct(complete$frequency) - c(1, 2)
    statistic <- 2 * (as.numeric(logLik(categorical)) - c(as.numeric(logLik(baseline)), linear))
    tibble(endpoint, comparison = c("any", "nonlinear"), statistic, df = degrees,
           p = pchisq(statistic, degrees, lower.tail = FALSE))
  })
}

trial_keys <- c("respondent_id", "topic", "condition")

occurrence_data <- function(trials, entries, target) {
  present <- entries |>
    filter(followup_category == target) |>
    distinct(across(all_of(trial_keys))) |>
    mutate(binary = 1L)
  trials |>
    left_join(present, by = trial_keys, relationship = "one-to-one") |>
    mutate(binary = replace_na(binary, 0L))
}

message_sets <- function(trials, settings, messages) {
  entries <- messages |>
    filter(followup_category != "abstain") |>
    select(all_of(trial_keys), followup_category, follow_up_index, exchange_completed) |>
    inner_join(trials, by = trial_keys, relationship = "many-to-one") |>
    arrange(respondent_id, topic, follow_up_index)
  list(capped = filter(entries, follow_up_index <= settings$attempt_cap),
       completed = filter(entries, exchange_completed == 1))
}

paired_models <- function(trials, entries, targets) {
  estimate <- function(rows, category, analysis) {
    complete <- rows |>
      filter(!is.na(frequency)) |>
      mutate(cluster = as.integer(factor(respondent_id))) |>
      arrange(cluster, topic)
    check(n_distinct(complete$binary) == 2, paste("Constant outcome for", category, analysis))
    fit <- geepack::geeglm(
      binary ~ informative + topic + use_centered, id = cluster, data = complete,
      family = binomial(), corstr = "independence", std.err = "san.se"
    )
    check(fit$geese$error == 0 && all(is.finite(coef(fit))) && all(diag(vcov(fit)) > 0),
          paste("Invalid GEE fit for", category, analysis, "Check sparse data."))
    terms <- c("informative", "use_centered")
    tibble(
      analysis, category, term = terms, people = n_distinct(complete$cluster),
      count = nrow(complete), coefficient = unname(coef(fit)[terms]),
      se = unname(sqrt(diag(vcov(fit)))[terms]), p = 2 * pnorm(-abs(coefficient / se)),
      odds_ratio = exp(coefficient), lower = exp(coefficient - qnorm(.975) * se),
      upper = exp(coefficient + qnorm(.975) * se)
    )
  }
  purrr::map_dfr(targets, function(target) {
    occurrence <- occurrence_data(trials, entries, target)
    composition <- mutate(entries, binary = as.integer(followup_category == target))
    bind_rows(estimate(occurrence, target, "occurrence_gee"),
              estimate(composition, target, "composition"))
  }) |>
    mutate(q = p.adjust(p, "BH"), .by = c(analysis, term))
}

paired_counts <- function(trials, entries) {
  entries |>
    summarise(messages = n(), trials_with_code = n_distinct(respondent_id, topic),
              .by = c(condition, followup_category)) |>
    complete(condition, followup_category, fill = list(messages = 0L, trials_with_code = 0L)) |>
    left_join(count(trials, condition, name = "trials"), by = "condition") |>
    mutate(trial_pct = 100 * trials_with_code / trials,
           message_pct = 100 * messages / sum(messages), .by = condition)
}

analyze_messages <- function(trials, sets, targets) {
  list(
    models = purrr::imap_dfr(sets, ~ mutate(paired_models(trials, .x, targets), sample = .y)),
    counts = purrr::imap_dfr(sets, ~ mutate(paired_counts(trials, .x), sample = .y))
  )
}

prepare_analysis <- function(settings) {
  study <- read_study(settings)
  definitions <- jsonlite::read_json("input/scales.json", simplifyVector = TRUE)
  scored <- score_study(study$people, definitions)
  trials <- build_trials(study, scored$scores, settings)
  sets <- if (settings$include_coding) message_sets(trials, settings, study$messages)
  people <- left_join(scored$scores, participant_means(trials), by = "respondent_id",
                      relationship = "one-to-one")
  list(initial = study$initial, people = people, trials = trials, sets = sets,
       scales = scored$scales, summary = describe_trials(trials, settings))
}

analyze <- function(data, settings) {
  followups <- if (settings$include_coding) {
    analyze_messages(data$trials, data$sets, settings$targets)
  }
  correlations <- correlate_scores(data$people, settings)
  models <- fit_models(data$trials, settings)
  frequency <- test_frequency(data$trials, models, settings)
  output <- c(list(summary = data$summary, scales = data$scales, correlations = correlations,
                   frequency = frequency), models)
  tables <- c(output, followups)
  for (name in names(tables)) {
    table <- tables[[name]]
    check(nrow(table) > 0 && !anyNA(table) &&
            all(vapply(select(table, where(is.numeric)), function(x) all(is.finite(x)), logical(1))),
          paste("Incomplete or non-finite values in", name, "Check sample size, missing scores and convergence."))
  }
  c(list(settings = settings$metadata, followups = followups), output)
}

run_suffix <- function() {
  stamp <- Sys.getenv("TRUST_STAMP", format(Sys.time(), "%Y%m%d_%H%M%OS6", tz = "UTC"))
  check(grepl("^[0-9]{8}_[0-9]{6}([._][0-9]+)?$", stamp), "Invalid UTC run stamp.")
  paste0("_", sub(".", "_", stamp, fixed = TRUE))
}

export_tables <- function(record) {
  tables <- record[setdiff(names(record), c("settings", "followups"))]
  if (!is.null(record$followups)) {
    tables$followup_counts <- record$followups$counts
    tables$followup_models <- record$followups$models
  }
  tables
}

save_results <- function(record, prefix = "r", figures = NULL) {
  directory <- Sys.getenv("TRUST_RESULTS", file.path("output/runs", substring(run_suffix(), 2)))
  if (!dir.exists(directory)) check(dir.create(directory, recursive = TRUE), "Cannot create output folder.")
  tables <- export_tables(record)
  suffix <- run_suffix()
  stage <- tempfile(tmpdir = directory)
  check(dir.create(stage), "Cannot stage R results. Check write access.")
  on.exit(unlink(stage, recursive = TRUE), add = TRUE)
  for (name in names(tables)) {
    readr::write_csv(tables[[name]], file.path(stage, paste0(prefix, "_", name, ".csv")), na = "")
  }
  jsonlite::write_json(record, file.path(stage, paste0(prefix, ".json")), digits = 15,
                       pretty = TRUE, auto_unbox = TRUE, na = "null")
  if (length(figures)) {
    check(!is.null(names(figures)) && all(grepl("^[a-z0-9_]+$", names(figures))) &&
            !anyDuplicated(names(figures)), "Use unique lowercase names for the SVG figures.")
    check(all(file.exists(figures)) && all(file.size(figures) > 0), "Missing or empty SVG figure.")
    check(dir.create(file.path(stage, "figures")), "Cannot stage SVG figures.")
    filenames <- paste0(prefix, "_", names(figures), ".svg")
    check(all(file.copy(figures, file.path(stage, "figures", filenames))), "Cannot copy SVG figures.")
  }
  files <- list.files(stage, recursive = TRUE)
  targets <- file.path(directory, files)
  for (folder in unique(dirname(targets))) {
    if (!dir.exists(folder)) check(dir.create(folder), paste("Cannot create", folder))
  }
  existing <- file.exists(targets)
  targets[existing] <- sub("([.][^.]+)$", paste0(suffix, "\\1"), targets[existing])
  check(!any(file.exists(targets)), "Timestamp collision. Retry with a new run stamp.")
  for (index in seq_along(files)) {
    check(file.link(file.path(stage, files[index]), targets[index]),
          paste("Cannot write", targets[index], "Check local file permissions."))
  }
  invisible(targets)
}

source("source/r/occurrence.r", local = TRUE)
source("source/r/checks.r", local = TRUE)

# The paper reports category occurrence with the 21-point adaptive GLMM in R.
# Python uses a population-average GEE because its solver lacks this integration method.
analyze_paper <- function(data, settings) {
  paper <- paper_occurrence(data, settings)
  results <- c(analyze(data, settings), paper,
               list(composition_predictions = composition_predictions(data, settings)))
  if (settings$metadata$reference) {
    results$reference_checks <- reference_checks(data, results, settings)
  }
  results
}

run_analysis <- function() {
  settings <- read_configuration()
  data <- prepare_analysis(settings)
  record <- analyze_paper(data, settings)
  save_results(record)
}

if (sys.nframe() == 0L) {
  paths <- run_analysis()
  message("Saved ", length(paths), " files in ", dirname(paths[[1]]))
}
