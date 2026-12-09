# Formally verified algorithms: development plan

The target contribution is machine-checked algorithm correctness with a small, human-reviewed specification.
GeneFunnel and ImputeFinder remain separate methods and articles.
Their biological questions explain the contracts; empirical evaluations test usefulness, not theorem validity.

**Current status: GF-01, GF-02, and GF-03 have 24 checked exact-model theorems. ImputeFinder remains at the scaffold stage.**
Neither R package is formally verified. Human approval of both formal specifications remains pending.
GeneFunnel's proofs cover computational-form equivalence, the below-mean count bound, and eight score-property theorems over the initial rational domain.
GF-03 adds fourteen exact observation-policy and tagged-input validation theorems, including rejection and full ordered output.
R-object decoding, actual sparse storage, floating-point thresholds, and production execution remain unproved.
Existing tests, numerical checks, informal arguments for other properties, and scientific replay remain separate forms of evidence.

## Start here

| Project | Contract and next step | Progress ledger |
|---|---|---|
| GeneFunnel | [Exact score and implementation boundary](../../genefunnel-publication/verification/README.md) | [status.json](../../genefunnel-publication/verification/status.json) |
| ImputeFinder | [Fixed-cutoff routing and retention](../../imputefinder-publication/verification/README.md) | [status.json](../../imputefinder-publication/verification/status.json) |

Each publication repository owns its contract, obligation ledger, and any proof sources under `verification/`.
Its existing `package-source.json` identifies the evaluated software revision. The ledger maps obligations to source files at that revision.
A source-file map identifies intended correspondence; it is not a proof of correspondence.
Shared verification policy and tooling live here. Package repositories remain independently buildable.
GeneFunnel pins its bounded-mean production repair separately; supporting invariants do not close the production-refinement obligation.

## Small human review, expandable AI proof work

GeneFunnel pins Lean 4.35.0 and Mathlib revision `56a005855ea17e0b0958f73ec801ae140b0a1679` (Mathlib `v4.35.0`, the FVA pin).
Its lockfile pins all transitive dependencies. ImputeFinder requires no proof-tool installation at its scaffold stage.
Use this layout inside each publication's `verification/` directory:

```text
Spec.lean         independent score model and assumptions
ObservationSpec.lean  independent tagged inputs, validity, and output contract (GF-03)
Claims.lean       public correctness theorem statements and named proof references
Impl/             executable formal algorithm
Proof/            supporting lemmas and AI-generated proof bodies
lean-toolchain    exact checker version
lakefile.toml     explicit build targets and dependencies
lake-manifest.json  dependency lockfile, when dependencies are used
```

`Spec.lean` and `ObservationSpec.lean` must not import `Impl/` or `Proof/`.
Define acceptable outputs independently of the implementation. A theorem that restates the implementation is not the intended correctness result.
Proof agents may expand `Impl/` and `Proof/` without increasing the reviewed specification unnecessarily.
Changes to public assumptions, definitions, theorem statements, or trust settings require renewed human review.
Agents may propose those changes; they must not record their own approval as human approval.

The human review surface includes the contract, public theorem statements, and every definition that gives those statements their meaning.
Include transitive specification dependencies, input representations, trust settings, and the map to the executed function.
Use canonical, explicitly qualified names at this boundary. Hiding definitions in imports does not reduce the review surface.
Proof bodies need not receive line-by-line human review once the declared theorem and its trusted checking path are accepted.

Optimize for meaningful guarantees and a small semantic review surface, not maximum proof volume or a fixed line-count ratio.
A small but wrong specification can certify the wrong behavior.
Use ordinary and boundary examples to check intent and show that preconditions are satisfiable.
Examples complement the universal theorem; they do not replace it.

## Milestones and permitted claims

| Stage | Required evidence | Permitted description |
|---|---|---|
| 0. Scaffold | Draft contracts, ordered obligations, explicit gaps | Working toward formally verified algorithms |
| 1. Specified | Human-reviewed formal definitions and theorem statements; meaningful input witnesses | Formal specification available; correctness proof pending |
| 2. Model verified | Nonempty named theorem set; reproducible kernel checking; dependency and axiom audit | Named exact-model properties are machine-checked under listed assumptions |
| 3. Production connected | Execution of the verified kernel, or a machine-checked refinement to the shipped implementation | Only the named production properties covered by that connection |
| 4. Extended | One additional property or optimization at a time, with the same checks | Only the expanded scope actually established |

Machine checking can precede human approval. GeneFunnel's `model_checked` ledger status records that technical result, not completion of human review.
The stage table does not authorize skipping specification approval or production correspondence.
For each iteration, select the ledger's next obligation and keep the others unchanged.
Write an informal proof strategy and test the contract against counterexamples before formalizing.
Implement the algorithm and proof, then run the pinned checker and audit the exported theorem dependencies.
Record the exact specification, implementation, toolchain, and dependency revisions with the result.
Review the small specification diff and remaining integration gaps before updating the article's claims.
Preserve unsuccessful attempts as unresolved obligations, not admitted proofs in a claimed result.

GeneFunnel's algebraic kernel, score properties, and observation/validation policies are checked in the exact model.
GF-04 production and numerical refinement remains open.
Three supporting mean-bound invariants are audited separately through `tools/numerical_registry.py`; they do not receive GF-04 proof credit.
Run `python3 tools/test-numerical-gate.py --project ../genefunnel-publication` in addition to the unchanged legacy mutation suite.
The production probe and remaining boundary are documented in `genefunnel-publication/verification/NUMERICAL.md`.
Three conditional coverage theorems are audited separately through `tools/coverage_registry.py`.
Their independent rounded policy and source-pinned R probe are documented in `genefunnel-publication/verification/COVERAGE.md`.
Run `python3 tools/test-coverage-gate.py --project ../genefunnel-publication` alongside the existing mutation suites.
Seven arithmetic-model theorems in `tools/binary64_registry.py` derive these assumptions from nearest rounding over explicit finite binary64 numeric values.
Their contract and limits are in `genefunnel-publication/verification/BINARY64.md`; run `python3 tools/test-binary64-gate.py --project ../genefunnel-publication`.
They do not verify bit decoding, concrete ties-to-even, or R execution. The exact GF-03 policy and pending GF-04 ledger remain unchanged.
Six word-decoding theorems in `tools/encoding_registry.py` establish field round trips, finite-value equivalence, and coverage refinement for decoded cutoffs.
Their independent contract is in `genefunnel-publication/verification/ENCODING.md`.
Run `python3 tools/test-encoding-gate.py --project ../genefunnel-publication` alongside earlier registry controls.
The abstract word decoder does not verify R memory/NA decoding, concrete rounding, or source execution.
Six scalar floor/count theorems in `tools/count_registry.py` prove representation exactness, safe conversion, and rounded-policy refinement.
Their independent count relation and scalar-model boundary are in `genefunnel-publication/verification/COUNTS.md`.
Run `python3 tools/test-count-gate.py --project ../genefunnel-publication` alongside earlier registry controls.
They do not verify R primitives, concrete arithmetic, dispatch, or production execution.
Six operand-local theorems in `tools/local_rounding_registry.py` require successful nearest operations only on the supported count interval.
They establish option-valued threshold safety, rounded-policy refinement, and independence from behavior outside that interval.
The contract and proof-only completion boundary are in `genefunnel-publication/verification/LOCAL-ROUNDING.md`.
Run `python3 tools/test-local-rounding-gate.py --project ../genefunnel-publication` alongside earlier registry controls.
Concrete arithmetic and production correspondence remain unproved.
Six neighbor-search theorems in `tools/neighbor_registry.py` certify finite word-rank decoding, bounded bisection, and complete numeric adjacency.
The executable search uses exact rationals and 63 midpoint steps, without a nearest-rounding oracle.
The contract and remaining nearest-selection boundary are in `genefunnel-publication/verification/NEIGHBORS.md`.
Run `python3 tools/test-neighbor-gate.py --project ../genefunnel-publication` alongside earlier registry controls.
Those neighbor-search theorems do not themselves select a nearest endpoint or compose arithmetic.
Seven theorems in `tools/rounding_registry.py` separately certify executable nearest-even selection, exact domain rejection, representable fixed points, and local threshold composition.
The independent tie condition quantifies over every distinct equally near finite value; the composed threshold theorems no longer assume a nearest selector.
The contract and remaining source boundary are in `genefunnel-publication/verification/ROUNDING.md`.
Run `python3 tools/test-rounding-gate.py --project ../genefunnel-publication` alongside earlier registry controls.
The executable operation uses exact rationals on [0,2147483647]; it does not verify R primitives, source execution, compiler/FPU behavior, or the floating-point environment.
Six theorems in `tools/word_coverage_registry.py` separately certify checked parameter decoding, threshold safety, and exact acceptance/rejection for abstract binary64 parameter words and natural counts.
They enforce finite cutoff bounds, integral minimum bounds, declared-count bounds, and observed <= declared before producing a Boolean.
Their independent policy uses the rounded observed quotient, not the evaluated threshold; public theorems instantiate the existing executable nearest-even operation.
The contract and source boundary are in `genefunnel-publication/verification/WORD-COVERAGE.md`.
Run `python3 tools/test-word-coverage-gate.py --project ../genefunnel-publication` alongside earlier registry controls.
Abstract words do not verify R object/type/shape/NA decoding, primitive/source execution, or the floating-point environment.
Five theorems in `tools/rounded_cells_registry.py` separately certify rounded cell composition: complete result classification, derived admissibility and bounds, stricter-policy masking, and exact member/sample locality.
Their independent contract composes fused tagged observations, rounded observed-quotient acceptance, and the absolute-deviation score; the runtime composes the unchanged selector, checked word policy, and exact kernel.
The cell helper does not validate the whole input. Nonnegative bounds require the explicit all-row value-validity premise; production score arithmetic remains unproved.
The contract is in `genefunnel-publication/verification/ROUNDED-CELLS.md`; run `python3 tools/test-rounded-cells-gate.py --project ../genefunnel-publication` alongside earlier registry controls.
Five theorems in `tools/rounded_output_registry.py` separately certify whole-call tagged validation, rounded report correspondence, complete success/error results, retained-name/sample shape, and bounds for reported scores.
The model validates unused rows and skipped-set metadata, preserves every retained row/sample position, and proves internal traversal success for valid inputs.
Cell coverage is rounded; scores and global set diagnostics remain exact rationals. The contract and R/storage/dispatch/native-arithmetic boundary are in `genefunnel-publication/verification/ROUNDED-OUTPUT.md`.
Run `python3 tools/test-rounded-output-gate.py --project ../genefunnel-publication` alongside earlier registry controls.
Five theorems in `tools/score_error_registry.py` separately certify a conditional rational score-error budget.
They establish the exact half-open classification loss, its count-sensitive bound, strict-margin stability with mean ties, capped-center nonamplification, and composition with statistic/final-arithmetic residuals.
The occurring upper cap supplies the below-count bound. No native error constants, underflow/scaling/overflow/cleanup behavior, source refinement, or approximate whole-call output is proved.
The contract is in `genefunnel-publication/verification/SCORE-ERROR.md`; run `python3 tools/test-score-error-gate.py --project ../genefunnel-publication` alongside earlier registry controls.
ImputeFinder's `IF-01` remains planned. Neither obligation changes package defaults.

Six theorems in `tools/mean_underflow_registry.py` separately certify a finite-binary64 mean-underflow model.
They derive exact nonnegative accumulation below the normal boundary, guarded mean-underflow bounds, zero-only selection, and exact statistics/score correspondence.
No exact-sum premise is assumed. Native long-double/compiler behavior, final score rounding, and dense/sparse source correspondence remain outside the proof.
The contract is in `genefunnel-publication/verification/MEAN-UNDERFLOW.md`; run `python3 tools/test-mean-underflow-gate.py --project ../genefunnel-publication` alongside earlier registry controls.
The primary ledger and human approval state remain unchanged.

Seven theorems in `tools/direct_error_registry.py` derive concrete absolute-error budgets for bounded unscaled binary64 arithmetic.
They cover primitive nearest rounding, source-order accumulation, the rounded mean, five-operation finalization, an optional input-only guard, and ordinary/underflow score composition.
Three new witness statements receive exact-type checks in addition to the existing kind/axiom audit; all earlier witness policies remain unchanged.
The core numeric domains are broader than the optional static guard. No native long-double, scaling/fallback, source correspondence, or full-GF-04 claim follows.
The contract is `genefunnel-publication/verification/DIRECT-ERROR.md`; run `python3 tools/test-direct-error-gate.py --project ../genefunnel-publication` alongside the earlier required controls.

## Proof and execution trust boundary

The proof gate must check every exported correctness theorem, not merely build an empty project.
It must reject missing declarations, admitted proofs, and any unexpected transitive axiom dependencies.
The initial axiom allowlist is a subset of `propext`, `Classical.choice`, and `Quot.sound`.
Custom correctness axioms, `sorryAx`, and native-computation axioms are outside this policy.
Changing this policy requires explicit human review.

Inspect the executed definitions as well as the logical theorems.
Compiler substitutions, foreign implementations, unsafe code, or disabled kernel checking must not bypass the reviewed contract.
Source keyword searches are supporting diagnostics, not a complete certification procedure.
Run checking independently of the proof-generation session, from pinned sources and explicit build targets.

The trusted base still includes the proof checker and its foundations, plus the build and execution path relevant to the claim.
Compiler/runtime behavior, hardware, serialization, R/C++ wrappers, and floating-point arithmetic need explicit treatment where they affect that path.
An exact rational proof does not establish a floating-point error bound or verify the current R/C++ implementation.
Differential tests can reveal a mismatch; passing them does not prove refinement over all inputs.
Do not call the R packages verified while this connection remains unproved.

Formal correctness also does not establish biological validity, a missingness mechanism, pathway activation, statistical calibration, or superior performance.
Keep the existing scientific evaluations and unfavorable results for those separate questions.

## Executable checks

From `thesis-support/`:

```sh
python3 tools/test-verification.py
python3 tools/check-verification.py ../genefunnel-publication ../imputefinder-publication
python3 tools/check-verification.py ../genefunnel-publication --require-proofs
python3 tools/test-proof-gate.py --project ../genefunnel-publication
```

Use Python 3.11 or later. Prepare Lean dependencies with GeneFunnel's verification guide before running the final two commands.
The first two commands validate ledger shape, source-pin format, dependency order, and the presence of the contract.
They do not verify contract semantics, source correspondence, proof validity, or human approval.
Schema 1 admits scaffold plans only. Schema 2 admits only the implemented GF-01/GF-02/GF-03 theorem registry, with human approval and production correspondence pending.
The registry maps two theorems to GF-01, eight to GF-02, and fourteen to GF-03; an obligation cannot claim another obligation's proofs.
`--require-proofs` invokes `tools/proof_backend.py`, which checks source pins and compiles all local modules from a fresh snapshot.
The backend ignores project build products and saved receipts. It checks exact theorem types, declaration kinds, and transitive axiom dependencies.
It then runs `leanchecker --fresh Examples` on the new build, replaying the imported declaration closure into an empty kernel environment.
This is a second use of the same Lean kernel, not an independently implemented verifier.
The generated audit, backend, fixed `observation_registry.py`, toolchain, dependencies, specifications, and outputs remain part of the review and trust boundary.
Dependency binaries may come from the Mathlib cache; replay checks their logical declarations rather than relying only on their serialized contents.
Compiler execution, dependency build hooks, and the host environment remain trusted where relevant; this is not a hostile-code sandbox.
The ignored `.checks/proof-report.json` records source hashes and the invocation's results. A previous report never satisfies the gate.
The mutation suite preserves missing/admitted-proof, false-precondition, custom-axiom, coefficient, tie, and stale-build controls.
It also rejects missing or weakened GF-02/GF-03 claims, non-theorem declarations, incorrect examples, and eleven altered observation-policy implementations.
The independent observation specification cannot import implementation or proof modules.
Requiring proofs for ImputeFinder, alone or with GeneFunnel, must still fail.
CI runs 11 scaffold tests, 15 primary registry/parser tests, three mean-registry tests, three coverage-registry tests, four binary64-registry tests, four encoding-registry tests, four count-registry tests, five local-rounding-registry tests, five neighbor-registry tests, five nearest-even-rounding-registry tests, five word-coverage-registry tests, five rounded-cell-registry tests, five rounded-output-registry tests, five score-error-registry tests, six mean-underflow-registry tests, and six direct-error-registry tests without Lean.
This configuration is not evidence of a hosted proof pass.

Render current HTML drafts from existing results, without replacing Word review copies or regenerating scientific evidence:

```sh
Rscript tools/render-verification-drafts.R
```

In the retained workspace, first source `../.agent/publication-env.sh` to select the publication dependencies.
The renderer accepts an optional workspace path when the repositories are not siblings of this checkout.

## Design references

The [verified mesh-intersection project](https://github.com/schildep/verified-3d-mesh-intersection) demonstrates specification-led iteration and explicit theorem/axiom checks.
This workflow adopts that organization, not its proof results or claimed review size.
Lean documents its foundational assumptions in [Axioms and Computation](https://lean-lang.org/theorem_proving_in_lean4/Axioms-and-Computation/).
