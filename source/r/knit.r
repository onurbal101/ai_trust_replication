knit_report <- function(input = "trust.rmd", stage = NULL) {
  source("trust.r", local = TRUE)
  self_managed <- is.null(stage)
  if (self_managed) {
    stage <- tempfile(tmpdir = ".")
    check(dir.create(stage), "Cannot create a temporary folder in the project.")
    on.exit(unlink(stage, recursive = TRUE), add = TRUE)
  }
  stage <- normalizePath(stage, mustWork = TRUE)
  if (!rmarkdown::pandoc_available()) {
    tools_dir <- normalizePath(file.path(R.home(), "..", "..", "bin"), mustWork = FALSE)
    check(file.exists(file.path(tools_dir, "pandoc")), "Install Pandoc or add its folder to PATH.")
    Sys.setenv(RSTUDIO_PANDOC = tools_dir)
  }
  result <- rmarkdown::render(input, output_file = "raw_r.html", output_dir = stage,
                              intermediates_dir = stage, quiet = TRUE, envir = new.env())
  if (!self_managed) return(invisible(result))
  if (!dir.exists("reports")) check(dir.create("reports"), "Cannot create reports.")
  target <- "reports/trust_r.html"
  if (file.exists(target)) target <- paste0("reports/trust_r", run_suffix(), ".html")
  check(file.link(result, target), paste("Cannot create", target, "Check permissions or the timestamp."))
  normalizePath(target)
}

if (sys.nframe() == 0L) {
  stage <- Sys.getenv("TRUST_KNIT_STAGE", unset = NA_character_)
  print(knit_report(stage = if (is.na(stage)) NULL else stage))
}
