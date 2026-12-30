source("source/r/refit_protocol.r", local = TRUE)

if (sys.nframe() == 0L) {
  arguments <- commandArgs(trailingOnly = TRUE)
  check(!length(arguments) || identical(arguments, "--sensitivity"),
        "Usage: Rscript --vanilla source/r/exploratory.r [--sensitivity]")
  run_exploratory(sensitivity = length(arguments) > 0L)
}
