directory <- normalizePath("environment", mustWork = TRUE)
library_path <- file.path(directory, "library")
lockfile <- file.path(directory, "renv.lock")
required_version <- readLines(file.path(directory, ".r-version"), warn = FALSE)
if (getRversion() != required_version) {
  stop("Use R ", required_version, " for this lockfile. Found ", getRversion(), call. = FALSE)
}
if (!dir.exists(library_path) && !dir.create(library_path)) {
  stop("Cannot create the local R library. Check folder permissions.", call. = FALSE)
}
.libPaths(c(library_path, .libPaths()))
if (!requireNamespace("renv", quietly = TRUE)) {
  install.packages("renv", lib = library_path, repos = "https://cloud.r-project.org")
}
renv::restore(project = directory, library = library_path, lockfile = lockfile, prompt = FALSE)
