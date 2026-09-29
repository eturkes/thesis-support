# Formally verified algorithms: development plan

The target contribution is machine-checked algorithm correctness with a small, human-reviewed specification.
GeneFunnel and ImputeFinder remain separate methods and articles.
Their biological questions explain the contracts; empirical evaluations test usefulness, not theorem validity.

**Current status: scaffold only. Neither algorithm nor either R package is formally verified.**
There are no checked theorems, approved formal specifications, or implemented proof gates in these workspaces.
Existing tests, numerical checks, informal mathematical arguments, and evidence replay remain separate forms of evidence.

## Start here

| Project | Contract and next step | Progress ledger |
|---|---|---|
| GeneFunnel | [Exact score and implementation boundary](../../genefunnel-publication/verification/README.md) | [status.json](../../genefunnel-publication/verification/status.json) |
| ImputeFinder | [Fixed-cutoff routing and retention](../../imputefinder-publication/verification/README.md) | [status.json](../../imputefinder-publication/verification/status.json) |

Each publication repository owns three files under `verification/`: `README.md`, `CONTRACT.md`, and `status.json`.
Its existing `package-source.json` identifies the evaluated software revision. The ledger maps obligations to source files at that revision.
A source-file map identifies intended correspondence; it is not a proof of correspondence.
Shared verification policy and tooling live here. Package repositories remain independently buildable and unchanged.

## Small human review, expandable AI proof work

Use Lean 4 for the first formalization. Pin the toolchain and dependency revisions when adding the first executable proof workspace.
No Lean project or dependency installation is required for this planning stage.
Add the following layout inside each publication's `verification/` directory as the relevant work starts:

```text
Spec.lean         independent data model, assumptions, and output contract
Claims.lean       public correctness theorem statements and named proof references
Impl/             executable formal algorithm
Proof/            supporting lemmas and AI-generated proof bodies
lean-toolchain    exact checker version
lakefile.toml     explicit build targets and dependencies
lake-manifest.json  dependency lockfile, when dependencies are used
```

`Spec.lean` must not import `Impl/` or `Proof/`.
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
| 0. Scaffold | Draft contracts, ordered obligations, explicit gaps | Working toward formally verified algorithms; current stage |
| 1. Specified | Human-reviewed formal definitions and theorem statements; meaningful input witnesses | Formal specification available; correctness proof pending |
| 2. Model verified | Nonempty named theorem set; reproducible kernel checking; dependency and axiom audit | Named exact-model properties are machine-checked under listed assumptions |
| 3. Production connected | Execution of the verified kernel, or a machine-checked refinement to the shipped implementation | Only the named production properties covered by that connection |
| 4. Extended | One additional property or optimization at a time, with the same checks | Only the expanded scope actually established |

For each iteration, select the ledger's next obligation and keep the others unchanged.
Write an informal proof strategy and test the contract against counterexamples before formalizing.
Implement the algorithm and proof, then run the pinned checker and audit the exported theorem dependencies.
Record the exact specification, implementation, toolchain, and dependency revisions with the result.
Review the small specification diff and remaining integration gaps before updating the article's claims.
Preserve unsuccessful attempts as unresolved obligations, not admitted proofs in a claimed result.

Start with `IF-01` to exercise the discrete routing workflow without numerical integration.
Develop `GF-01` separately as the first algebraic kernel. Neither obligation changes package defaults.

## Proof and execution trust boundary

A future proof gate must check every exported correctness theorem, not merely build an empty project.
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

## Checks at this stage

From `thesis-support/`:

```sh
python3 tools/test-verification.py
python3 tools/check-verification.py ../genefunnel-publication ../imputefinder-publication
python3 tools/check-verification.py ../genefunnel-publication ../imputefinder-publication --require-proofs
```

The first two commands check the planning structure. The third must exit with status 1 because no proof checker exists yet.
The structural checker validates ledger shape, source-pin format, dependency order, and the presence of the draft contract.
It does not verify contract semantics, source correspondence, proof validity, or human approval.
Schema version 1 admits scaffold plans only. Add an actual proof-checking backend before extending the schema to record checked results.
CI runs checker regression tests; it is not a formal-verification badge or evidence of a hosted pass.

Render current HTML drafts from existing results, without replacing Word review copies or regenerating scientific evidence:

```sh
Rscript tools/render-verification-drafts.R
```

In the retained workspace, first source `../.agent/publication-env.sh` to select the publication dependencies.
The renderer accepts an optional workspace path when the repositories are not siblings of this checkout.

## Design references

The [verified mesh-intersection project](https://github.com/schildep/verified-3d-mesh-intersection) demonstrates specification-led iteration and explicit theorem/axiom checks.
This scaffold adopts that organization, not its proof results or claimed review size.
Lean documents its foundational assumptions in [Axioms and Computation](https://lean-lang.org/theorem_proving_in_lean4/Axioms-and-Computation/).
