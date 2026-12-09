# Thesis workspace support

This repository owns development automation for the separate GeneFunnel and ImputeFinder R packages.
It is not a Bioconductor software package.
The research direction is now [formally verified algorithms with small reviewable contracts](verification/README.md).
GeneFunnel has 24 checked exact-model theorems across GF-01, GF-02, and GF-03; ImputeFinder remains at the scaffold stage.
GF-03 covers exact observation policies and tagged-input validation, not the R decoder or production execution.
GeneFunnel also has a bounded-mean production repair, three supporting invariants, three conditional coverage theorems, and seven finite-binary64 arithmetic-model theorems.
Six additional word-decoding theorems connect canonical 64-bit words to that finite-value model, not to R memory or execution.
Six neighbor-search theorems certify exact-rational bisection and adjacent binary64 words, not a concrete rounding rule or R execution.
Seven nearest-even-rounding theorems and six validated word-coverage theorems compose executable exact-rational arithmetic with checked scalar parameters and acceptance/rejection.
Five rounded-cell composition theorems connect those checked scalar policies to tagged observations, exact scores, bounds, policy strengthening, and locality.
These auxiliary registries remain separate from production proof credit. Full GF-04 refinement remains open.
Neither production package is formally verified. Human specification approval remains pending.

## Repository boundaries

| Repository | Contents |
|---|---|
| `genefunnel` | GeneFunnel software, standard package documentation, tests, examples, and small fixtures |
| `imputefinder` | ImputeFinder software, standard package documentation, tests, examples, and small fixtures |
| `genefunnel-publication` | GeneFunnel manuscript, verification contract and obligations, research evidence, and publication reviews |
| `imputefinder-publication` | ImputeFinder manuscript, verification contract and obligations, research evidence, and publication reviews |
| `thesis-support` | Shared check and rendering tools, CI, and repository-boundary enforcement |

Keep these repositories as siblings. Package repositories must remain independently buildable.
They must not reference the publication repositories, support tools, or workspace-specific agent instructions.
Standard method citations, `inst/CITATION`, scientific documentation, and fixture provenance remain with the software.
The `data-raw/` recipes remain because they reproduce bundled package fixtures.

Bioconductor guidance: [package submissions](https://contributions.bioconductor.org/bioconductor-package-submissions.html),
[undesirable files](https://contributions.bioconductor.org/general.html#undesirable-files),
and [documentation and data recipes](https://contributions.bioconductor.org/docs.html).
The boundary gate enforces this workspace's stricter separation policy. It does not certify submission eligibility.

## Verification gates

The [shared workflow](verification/README.md) separates scaffold checks, model proofs, and production integration.
Run these structural checks from this repository:

```sh
python3 tools/test-verification.py
python3 tools/check-verification.py ../genefunnel-publication ../imputefinder-publication
```

Ledger checks do not certify mathematical correctness. Use Python 3.11 or later for these tools.
Prepare the pinned Lean dependencies with the GeneFunnel verification guide, then run:

```sh
python3 tools/check-verification.py ../genefunnel-publication --require-proofs
python3 tools/test-proof-gate.py --project ../genefunnel-publication
```

The proof gate rebuilds sources, checks theorem types and axioms, and replays imported declarations into an empty kernel environment.
Adding `--require-proofs` for ImputeFinder still fails because it has no checked proofs.
CI runs ledger and parser regression tests, not the publication-owned Lean proof workspace.

## Package and empirical checks

From this repository, with package dependencies and Python 3.10 or later installed:

```sh
python3 tools/test-boundaries.py
python3 tools/check-boundaries.py ../genefunnel ../imputefinder
Rscript tools/check-package.R ../genefunnel --bioc
Rscript tools/check-package.R ../imputefinder --bioc
```

The check runner copies current package sources into `.checks/`, then builds and checks that disposable copy.
It requires `R CMD check` to report `Status: OK`.
The optional BiocCheck step fails on errors or warnings and needs upstream network services.
Run `BiocCheck::BiocCheckGitClone()` separately when preparing a Bioconductor submission.
No check output, native object, or generated vignette is written into a package checkout.

Regenerate a package README figure after installing the corresponding package:

```sh
Rscript tools/render-quickstart.R ../genefunnel
Rscript tools/render-quickstart.R ../imputefinder
```

Regenerate publication evidence without changing the original manuscripts, results, or figures:

```sh
python3 tools/check-publications.py genefunnel imputefinder
```

Install the publication dependencies first. In the retained workspace, source `../.agent/publication-env.sh` to select the local libraries.
The runner requires clean software checkouts at the revisions recorded by the publication repositories.
It copies sources into `.checks/`, generates evidence from empty output directories, and compares the original evidence hashes.
The original research outputs remain untouched; logs and disposable copies remain under `.checks/`.

CI lives in `.github/workflows/check.yaml`. It checks separately cloned software repositories.
Run the workflow manually with separate software revisions, or use the package `main` branches by default.
Package pushes do not trigger this support repository's workflow.
The support repository is public. GitHub Actions runs this workflow on each push and pull request.

## Collaborator Word drafts

`tools/prepare-manuscript-docx.py` formats rendered manuscript DOCX files for collaborator review.
It preserves manuscript text, table values, equation markup, and figure bytes while adding review formatting and enabling Track Changes.
The script checks these invariants before saving. Its inline dependency specification pins `python-docx` for `uv run`.

Run from this repository after rendering the R Markdown masters:

```sh
uv run tools/prepare-manuscript-docx.py ../genefunnel-publication/publication/article.docx ../genefunnel-publication/publication/genefunnel_manuscript.docx --project genefunnel
uv run tools/prepare-manuscript-docx.py ../imputefinder-publication/publication/manuscript.docx ../imputefinder-publication/publication/imputefinder_manuscript.docx --project imputefinder
```

These commands replace the named review copies. Preserve annotated copies before refreshing them.
The layout profiles require the current table inventories. After any content change, render and inspect every page before circulation.
Archive returned reviewer files unchanged and merge accepted edits into the R Markdown masters.

## Local workspace material

Existing check directories and generated files are retained under ignored `.artifacts/legacy/`.
The workspace `.agent/`, `.scratch/`, `.R-library/`, thesis PDF, and `PUBLICATION.md` remain outside the software repositories.
Publication caches and isolated libraries stay ignored in their publication repositories.
Source history remains intact in the software repositories; the publication repositories also retain publication-only ancestry.
This split changes current repository contents, not historical package commits.
Remote creation and pushes remain owner-managed.
