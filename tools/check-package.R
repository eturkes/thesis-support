# Run from any directory; dependencies must already be installed.
args <- commandArgs(trailingOnly = TRUE)
if (!length(args) || startsWith(args[[1L]], "--") ||
    any(!args[-1L] %in% "--bioc") || anyDuplicated(args)) {
    stop("Usage: Rscript tools/check-package.R PACKAGE_DIR [--bioc]",
        call. = FALSE)
}
script <- sub("^--file=", "", grep("^--file=", commandArgs(), value = TRUE))
if (length(script) != 1L) {
    stop("Run this file with Rscript.", call. = FALSE)
}
support <- dirname(dirname(normalizePath(script, mustWork = TRUE)))
root <- normalizePath(args[[1L]], mustWork = TRUE)
description <- read.dcf(file.path(root, "DESCRIPTION"))
package <- description[1L, "Package"]
version <- description[1L, "Version"]
python <- Sys.which("python3")
if (!nzchar(python)) python <- Sys.which("python")
if (!nzchar(python)) stop("Install Python 3 for the repository boundary gate.")
status <- system2(python, c(shQuote(file.path(support, "tools",
    "check-boundaries.py")), shQuote(root)))
if (!identical(status, 0L)) stop("Repository boundary check failed.")
output <- file.path(support, ".checks")
dir.create(output, showWarnings = FALSE)
work <- tempfile(paste0(package, "-"), tmpdir = output)
dir.create(work)
work <- normalizePath(work, mustWork = TRUE)
message("Check output: ", work)
if (!nzchar(Sys.getenv("TZ"))) {
    Sys.setenv(TZ = "UTC")
}
writeLines(capture.output(sessionInfo()), file.path(work, "session-info.log"))
r <- file.path(R.home("bin"), if (.Platform$OS.type == "windows") "R.exe" else "R")
Sys.setenv(R_LIBS = paste(.libPaths(), collapse = .Platform$path.sep))

# Build a disposable source copy so checks never write into package checkouts.
files <- system2("git", c("-C", shQuote(root), "ls-files", "--cached",
    "--others", "--exclude-standard"), stdout = TRUE)
if (!is.null(attr(files, "status"))) stop("Cannot enumerate package sources.")
files <- unique(files[file.exists(file.path(root, files))])
source <- file.path(work, package)
dir.create(source)
for (path in files) {
    target <- file.path(source, path)
    dir.create(dirname(target), recursive = TRUE, showWarnings = FALSE)
    if (!file.copy(file.path(root, path), target, copy.mode = TRUE)) {
        stop("Cannot copy package source: ", path)
    }
}

run <- function(arguments, logfile) {
    logfile <- file.path(work, logfile)
    status <- system2(r, arguments, stdout = logfile, stderr = logfile)
    if (!identical(status, 0L)) {
        cat(tail(readLines(logfile, warn = FALSE), 60L), sep = "\n")
        stop("Command failed; inspect ", logfile, call. = FALSE)
    }
    invisible(logfile)
}

setwd(work)
run(c("CMD", "build", shQuote(source)), "build.log")
archive <- file.path(work, paste0(package, "_", version, ".tar.gz"))
if (!file.exists(archive)) {
    stop("The source build did not create the expected archive.", call. = FALSE)
}
run(c("CMD", "check", "--no-manual", shQuote(archive)), "check.log")
checklog <- file.path(work, paste0(package, ".Rcheck"), "00check.log")
lines <- readLines(checklog, warn = FALSE)
if (!any(grepl("^Status: OK[[:space:]]*$", lines))) {
    cat(tail(lines, 60L), sep = "\n")
    stop("R CMD check did not report Status: OK.", call. = FALSE)
}

if ("--bioc" %in% args) {
    if (!requireNamespace("BiocCheck", quietly = TRUE)) {
        stop("Install BiocCheck before using --bioc.", call. = FALSE)
    }
    expression <- paste(
        "a <- commandArgs(TRUE);",
        "result <- BiocCheck::BiocCheck(a[[1L]], checkDir = a[[2L]],",
        "`new-package` = TRUE);",
        "if (length(result$error) || length(result$warning)) quit(status = 1L)"
    )
    run(c("--vanilla", "--slave", "-e", shQuote(expression), "--args",
        shQuote(archive), shQuote(work)), "bioccheck.log")
}
message(package, " ", version, ": all requested checks passed.")
