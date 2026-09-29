# Render narrative changes from retained results without replacing review copies.
script <- sub("^--file=", "", grep("^--file=", commandArgs(), value = TRUE))
support <- dirname(dirname(normalizePath(script, mustWork = TRUE)))
args <- commandArgs(trailingOnly = TRUE)
if (length(args) > 1L) stop("Usage: render-verification-drafts.R [workspace]")
workspace <- normalizePath(if (length(args)) args[[1L]] else dirname(support),
    mustWork = TRUE)
if (!requireNamespace("rmarkdown", quietly = TRUE)) stop("Install rmarkdown first.")
projects <- c(genefunnel = "article.Rmd", imputefinder = "manuscript.Rmd")
for (project in names(projects)) {
    root <- file.path(workspace, paste0(project, "-publication"))
    source <- file.path(root, "publication", projects[[project]])
    # Existing GeneFunnel chunks read relative to publication/; ImputeFinder uses root.
    knit_root <- if (project == "genefunnel") dirname(source) else root
    rmarkdown::render(source, output_format = "html_document",
        knit_root_dir = knit_root, quiet = TRUE, envir = new.env(parent = globalenv()))
    message(project, ": HTML rendered from existing results")
}
