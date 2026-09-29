# Support scope

- Owner = shared gates, CI, repository-boundary policy + maintenance tooling; software/publication sources stay in sibling repos.
- Formal-verification policy = `verification/README.md`; project contracts + obligation ledgers live in sibling publication repos. GF-01 = two checked rational-model theorems; GF-02 = eight checked exact score-property theorems; GF-03 = next; ImputeFinder = scaffold. Human approval + production correspondence remain pending.
- Ledger gate = `python3 tools/test-verification.py`; `python3 tools/check-verification.py ../genefunnel-publication ../imputefinder-publication`. GF proof gate = `python3 tools/check-verification.py ../genefunnel-publication --require-proofs`; regression + real mutation gate = `python3 tools/test-proof-gate.py --project ../genefunnel-publication`. Python >=3.11; setup = publication `verification/README.md`. ImputeFinder proof-required checks must fail.
- Proof policy = fresh source builds + exact theorem types/kinds + transitive axiom audit + `leanchecker --fresh Examples`. Receipts identify inputs; they never replace rerunning the gate. HTML-only narrative render = `Rscript tools/render-verification-drafts.R`.
- Gate = `python3 tools/test-boundaries.py`; `python3 tools/check-boundaries.py ../genefunnel ../imputefinder`; `Rscript tools/check-package.R ../<package> [--bioc]`.
- Publication migration gate = `python3 tools/check-publications.py genefunnel imputefinder`; requires publication dependencies + clean pinned software revisions; fresh evidence stays in disposable copies.
- Package source/build outputs stay separate; `.checks/` = disposable verification, `.artifacts/legacy/` = preserved local artifacts, both ignored.
- Preserve independently buildable package repositories; keep their references package-facing. README owns boundary rationale.
- Remote operations = owner-managed; configured CI is not evidence of a hosted pass.
- Word review formatter = `uv run tools/prepare-manuscript-docx.py <rendered.docx> <review.docx> --project <genefunnel|imputefinder>`; README owns commands + review-copy handling; content invariants + full-page visual QA required.
