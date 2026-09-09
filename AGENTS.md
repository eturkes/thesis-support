# Support scope

- Owner = shared gates, CI, repository-boundary policy + maintenance tooling; software/publication sources stay in sibling repos.
- Gate = `python3 tools/test-boundaries.py`; `python3 tools/check-boundaries.py ../genefunnel ../imputefinder`; `Rscript tools/check-package.R ../<package> [--bioc]`.
- Publication migration gate = `python3 tools/check-publications.py genefunnel imputefinder`; requires publication dependencies + clean pinned software revisions; fresh evidence stays in disposable copies.
- Package source/build outputs stay separate; `.checks/` = disposable verification, `.artifacts/legacy/` = preserved local artifacts, both ignored.
- Preserve independently buildable package repositories; keep their references package-facing. README owns boundary rationale.
- Remote operations = owner-managed; configured CI is not evidence of a hosted pass.
- Word review formatter = `uv run tools/prepare-manuscript-docx.py <rendered.docx> <review.docx> --project <genefunnel|imputefinder>`; README owns commands + review-copy handling; content invariants + full-page visual QA required.
