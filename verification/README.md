# Formally verified algorithms: development plan

The target contribution is machine-checked algorithm correctness with a small, human-reviewed specification.
GeneFunnel and ImputeFinder remain separate methods and articles.
Their biological questions explain the contracts; empirical evaluations test usefulness, not theorem validity.

**Current status: GF-01 and GF-02 have ten checked exact-model theorems. ImputeFinder remains at the scaffold stage.**
Neither R package is formally verified. Human approval of both formal specifications remains pending.
GeneFunnel's proofs cover computational-form equivalence, the below-mean count bound, and eight score-property theorems over the initial rational domain.
Existing tests, numerical checks, informal arguments for other properties, and scientific replay remain separate forms of evidence.

## Start here

| Project | Contract and next step | Progress ledger |
|---|---|---|
| GeneFunnel | [Exact score and implementation boundary](../../genefunnel-publication/verification/README.md) | [status.json](../../genefunnel-publication/verification/status.json) |
| ImputeFinder | [Fixed-cutoff routing and retention](../../imputefinder-publication/verification/README.md) | [status.json](../../imputefinder-publication/verification/status.json) |

Each publication repository owns its contract, obligation ledger, and any proof sources under `verification/`.
Its existing `package-source.json` identifies the evaluated software revision. The ledger maps obligations to source files at that revision.
A source-file map identifies intended correspondence; it is not a proof of correspondence.
Shared verification policy and tooling live here. Package repositories remain independently buildable and unchanged.

## Small human review, expandable AI proof work

GeneFunnel pins Lean 4.34.1 and Mathlib revision `d13f23b723b8a846827a245b89c10fc7d3f11612`.
Its lockfile pins all transitive dependencies. ImputeFinder requires no proof-tool installation at its scaffold stage.
Use this layout inside each publication's `verification/` directory:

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

GeneFunnel's algebraic kernel, `GF-01`, and score properties, `GF-02`, are checked; observation policies, `GF-03`, are next.
ImputeFinder's `IF-01` remains planned. Neither obligation changes package defaults.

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
Schema 1 admits scaffold plans only. Schema 2 admits only the implemented GF-01/GF-02 theorem registry, with human approval and production correspondence pending.
The registry maps two theorems to GF-01 and eight to GF-02; an obligation cannot claim another obligation's proofs.
`--require-proofs` invokes `tools/proof_backend.py`, which checks source pins and compiles all local modules from a fresh snapshot.
The backend ignores project build products and saved receipts. It checks exact theorem types, declaration kinds, and transitive axiom dependencies.
It then runs `leanchecker --fresh Examples` on the new build, replaying the imported declaration closure into an empty kernel environment.
This is a second use of the same Lean kernel, not an independently implemented verifier.
The generated audit, backend, toolchain, dependencies, specification, and output definitions remain part of the review and trust boundary.
Dependency binaries may come from the Mathlib cache; replay checks their logical declarations rather than relying only on their serialized contents.
Compiler execution, dependency build hooks, and the host environment remain trusted where relevant; this is not a hostile-code sandbox.
The ignored `.checks/proof-report.json` records source hashes and the invocation's results. A previous report never satisfies the gate.
The mutation suite preserves missing/admitted-proof, false-precondition, custom-axiom, coefficient, tie, and stale-build controls.
It also rejects missing or weakened GF-02 claims, a definition substituted for a theorem, and an incorrect mixture example.
Requiring proofs for ImputeFinder, alone or with GeneFunnel, must still fail.
CI runs the 11 scaffold tests and 11 proof-registry/parser tests without Lean; it is not evidence of a hosted proof pass.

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
