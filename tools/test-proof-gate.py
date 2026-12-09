#!/usr/bin/env python3
"""Regression and mutation controls for the GF-01/GF-02/GF-03 proof gate (Python 3.11+)."""
import argparse
import importlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

spec = importlib.util.spec_from_file_location(
    "verification", Path(__file__).with_name("check-verification.py"))
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)
PROJECT = None
observation_spec = importlib.util.spec_from_file_location(
    "observation_tests", Path(__file__).with_name("test-observation-gate.py"))
observation_tests = importlib.util.module_from_spec(observation_spec)
observation_spec.loader.exec_module(observation_tests)
GF03_NAMES = observation_tests.GF03_NAMES
GF03Registry = observation_tests.GF03Registry


def backend():
    return importlib.import_module("proof_backend")


def rejection_pattern(root, name):
    """Audit, or the compile of a later module that uses the claim: a changed claim fails there first."""
    modules = backend().MODULES
    short = re.escape(name.rsplit(".", 1)[1])
    users = []
    for module in modules[modules.index("Claims") + 1:]:
        path = module.replace(".", "/") + ".lean"
        text = (root / "verification" / path).read_text()
        if re.search(r"(?m)^import Claims$", text) and re.search(rf"\b{short}\b", text):
            users.append(re.escape(path))
    return "|".join(["Audit", *users])


class AuditParser(unittest.TestCase):
    def test_failure_message_keeps_early_errors(self):
        # Lean prints an audit error ahead of the long axiom listing; the message must keep it.
        # The command line echoes into the message: assemble the error text at runtime.
        script = ("print('Audit.lean:5:0: error: Missing theorem ' + 'declaration: X'); "
                  "print('x' * 20000); raise SystemExit(1)")
        with self.assertRaisesRegex(ValueError, "Missing theorem declaration: X"):
            backend().run([sys.executable, "-c", script], Path.cwd())

    def test_allowlisted_axioms(self):
        b = backend()
        result = b.parse_axioms("'Claim' depends on axioms: [propext, Classical.choice, Quot.sound]", ["Claim"])
        self.assertEqual(result, {"Claim": ["Classical.choice", "Quot.sound", "propext"]})

    def test_axiom_free_theorem(self):
        self.assertEqual(backend().parse_axioms("'Claim' does not depend on any axioms", ["Claim"]), {"Claim": []})

    def test_missing_duplicate_or_unexpected_output(self):
        for output in ["", "'Other' depends on axioms: []",
                       "'Claim' depends on axioms: []\n'Claim' depends on axioms: []"]:
            with self.subTest(output=output), self.assertRaises(ValueError):
                backend().parse_axioms(output, ["Claim"])

    def test_transitive_untrusted_axioms(self):
        for axiom in ["sorryAx", "Lean.ofReduceBool", "Injected.assumption"]:
            with self.subTest(axiom=axiom), self.assertRaises(ValueError):
                backend().parse_axioms(f"'Claim' depends on axioms: [{axiom}]", ["Claim"])


GF02_NAMES = [
    "GeneFunnel.Claims.score_bounds",
    "GeneFunnel.Claims.permutation_invariant",
    "GeneFunnel.Claims.nonnegative_scaling",
    "GeneFunnel.Claims.equal_values_total",
    "GeneFunnel.Claims.single_positive_zero",
    "GeneFunnel.Claims.translation",
    "GeneFunnel.Claims.coordinatewise_monotone",
    "GeneFunnel.Claims.concave",
]


class GF02Registry(unittest.TestCase):
    def test_complete_property_registry(self):
        self.assertEqual(list(backend().THEOREM_TYPES)[2:10], GF02_NAMES)
        self.assertEqual(backend().OBLIGATION_THEOREMS["GF-02"], GF02_NAMES)

    def test_property_sources_are_freshly_compiled(self):
        self.assertIn("Proof.Properties", backend().MODULES)
        self.assertIn("GeneFunnel.Examples.property_checks", backend().EXAMPLES)

    def test_property_types_and_axioms_are_audited(self):
        audit = backend().audit_source()
        for name in GF02_NAMES:
            with self.subTest(theorem=name):
                self.assertIn(f"#check ({name} : ", audit)
                self.assertIn(f"#print axioms {name}", audit)
                self.assertIn(f"env.find? `{name}", audit)


class ModelLedger(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "verification").mkdir()
        (self.root / "verification/CONTRACT.md").write_text("# Proposed contract\n")
        (self.root / "package-source.json").write_text(json.dumps(
            {"package": "genefunnel", "commit": "a" * 40, "tree": "b" * 40}))
        self.plan = {
            "schema_version": 2, "package": "genefunnel", "stage": "model_checked",
            "contract": "CONTRACT.md", "human_review": "pending",
            "proof_toolchain": "leanprover/lean4:v4.35.0",
            "checked_theorems": ["GeneFunnel.Claims.exact_score_eq_spec",
                                 "GeneFunnel.Claims.below_mean_count_bound", *GF02_NAMES, *GF03_NAMES],
            "implementation_connection": "unproved", "next_obligation": "GF-04",
            "obligations": [
                {"id": "GF-01", "status": "proved", "claim": "Exact kernel equivalence.",
                 "source_files": ["src/calculateScores.cpp"], "depends_on": [],
                 "theorems": ["GeneFunnel.Claims.exact_score_eq_spec",
                              "GeneFunnel.Claims.below_mean_count_bound"]},
                {"id": "GF-02", "status": "proved", "claim": "Exact score properties.",
                 "source_files": ["inst/SCIENTIFIC_SPEC.md"], "depends_on": ["GF-01"],
                 "theorems": list(GF02_NAMES)},
                {"id": "GF-03", "status": "proved", "claim": "Observation policies.",
                 "source_files": ["R/genefunnel.R"], "depends_on": ["GF-01"], "theorems": list(GF03_NAMES)},
                {"id": "GF-04", "status": "planned", "claim": "Production refinement.",
                 "source_files": ["src/calculateScores.cpp"], "depends_on": ["GF-02", "GF-03"], "theorems": []}]}

    def inspect(self):
        (self.root / "verification/status.json").write_text(json.dumps(self.plan))
        return checker.inspect_project(self.root)

    def test_model_ledger_and_unblocked_next_obligation(self):
        self.assertEqual(self.inspect(), self.plan)

    def test_no_empty_or_swapped_theorem_set(self):
        backend()  # These controls exercise the model backend, not the scaffold policy.
        for names in [[], ["True.intro"], self.plan["checked_theorems"] * 2]:
            with self.subTest(names=names):
                self.plan["checked_theorems"] = names
                with self.assertRaises(ValueError):
                    self.inspect()

    def test_no_approval_or_production_upgrade(self):
        backend()
        for key, value in [("human_review", "approved"), ("implementation_connection", "proved"),
                           ("proof_toolchain", "leanprover/lean4:stable")]:
            original = self.plan[key]
            self.plan[key] = value
            with self.subTest(field=key), self.assertRaises(ValueError):
                self.inspect()
            self.plan[key] = original

    def test_no_proof_credit_for_another_obligation(self):
        backend()
        original = json.dumps(self.plan)
        self.plan["obligations"][0]["id"] = "GF-03"
        self.plan["obligations"][1]["depends_on"] = ["GF-03"]
        with self.assertRaises(ValueError):
            self.inspect()
        for source, destination in [(0, 1), (1, 0), (0, 2), (2, 0), (1, 2), (2, 1)]:
            self.plan = json.loads(original)
            rows = self.plan["obligations"]
            rows[destination]["theorems"].append(rows[source]["theorems"].pop())
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "Unsupported theorem mapping"):
                self.inspect()


class RealProofControls(unittest.TestCase):
    def setUp(self):
        if PROJECT is None:
            self.skipTest("Use --project to run real Lean mutation controls")
        self.b = backend()
        temporary = tempfile.TemporaryDirectory(prefix="genefunnel-mutation-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        shutil.copy2(PROJECT / "package-source.json", self.root)
        shutil.copytree(PROJECT / "verification", self.root / "verification",
                        ignore=shutil.ignore_patterns(".lake"))
        # Reuse immutable dependency checkouts, never the project's build products.
        (self.root / "verification/.lake").mkdir()
        (self.root / "verification/.lake/packages").symlink_to(
            (PROJECT / "verification/.lake/packages").resolve(), target_is_directory=True)

    def replace(self, path, old, new):
        target = self.root / "verification" / path
        source = target.read_text()
        self.assertEqual(source.count(old), 1, f"Mutation anchor drift: {path}")
        target.write_text(source.replace(old, new))

    def check(self):
        return self.b.check_proofs(self.root)

    def rejected(self, name):
        with self.assertRaisesRegex(ValueError, rejection_pattern(self.root, name)) as rejection:
            self.check()
        # A timeout or a killed process names the module too; neither is mutation evidence.
        message = str(rejection.exception)
        self.assertFalse(message.startswith("Cannot run "), message)
        if message.startswith("Proof command failed ("):
            self.assertRegex(message, r"^Proof command failed \(1\):")

    def test_clean_proof(self):
        result = self.check()
        self.assertEqual(list(result["theorems"]), list(self.b.THEOREM_TYPES))
        self.assertIn("GeneFunnel.Examples.boundary_checks", result["examples"])
        self.assertEqual(result["kernel_replay"], ["leanchecker", "--fresh", "Examples"])

    def test_missing_declaration(self):
        self.replace("Claims.lean", "theorem exact_score_eq_spec", "theorem renamed_score_eq_spec")
        with self.assertRaisesRegex(ValueError, "Audit|declaration"):
            self.check()

    def test_admitted_proof(self):
        self.replace("Claims.lean", "GeneFunnel.Proof.computational_eq_spec xs hx.1", "by sorry")
        with self.assertRaisesRegex(ValueError, "sorry|axiom"):
            self.check()

    def test_vacuous_precondition(self):
        self.replace("Claims.lean",
                     "theorem exact_score_eq_spec (xs : List Rat) (hx : GeneFunnel.Spec.Admissible xs)",
                     "theorem exact_score_eq_spec (extra : False) (xs : List Rat) (_hx : GeneFunnel.Spec.Admissible xs)")
        self.replace("Claims.lean", "GeneFunnel.Proof.computational_eq_spec xs hx.1", "by cases extra")
        with self.assertRaisesRegex(ValueError, "Audit"):
            self.check()

    def test_transitive_custom_axiom(self):
        self.replace("Proof/Equivalence.lean", "namespace GeneFunnel.Proof",
                     "namespace GeneFunnel.Proof\n\naxiom injected : False\n\ntheorem hidden_bridge : False := injected")
        self.replace("Claims.lean", "GeneFunnel.Proof.computational_eq_spec xs hx.1",
                     "False.elim (And.left (And.intro GeneFunnel.Proof.hidden_bridge hx))")
        with self.assertRaisesRegex(ValueError, "Unexpected axioms"):
            self.check()

    def test_altered_implementation_ignores_stale_build(self):
        shutil.copytree(PROJECT / "verification/.lake/build",
                        self.root / "verification/.lake/build")
        self.assertTrue((self.root / "verification/.lake/build/lib/lean/Claims.olean").is_file())
        self.replace("Impl/Kernel.lean", "(xs.length : Rat) * below.sum",
                     "((xs.length : Rat) + 1) * below.sum")
        with self.assertRaisesRegex(ValueError, "Equivalence"):
            self.check()

    def test_mean_ties_cannot_enter_below_set(self):
        self.replace("Impl/Kernel.lean", "x < xs.sum", "x <= xs.sum")
        with self.assertRaisesRegex(ValueError, "Equivalence|Examples"):
            self.check()

    def test_missing_gf02_declarations(self):
        source = (self.root / "verification/Claims.lean").read_text()
        for name in GF02_NAMES:
            with self.subTest(theorem=name):
                short = name.rsplit(".", 1)[1]
                self.replace("Claims.lean", f"theorem {short}", f"theorem renamed_{short}")
                try:
                    self.rejected(name)
                finally:
                    (self.root / "verification/Claims.lean").write_text(source)

    def test_gf02_false_preconditions(self):
        source = (self.root / "verification/Claims.lean").read_text()
        for name in GF02_NAMES:
            with self.subTest(theorem=name):
                short = name.rsplit(".", 1)[1]
                self.replace("Claims.lean", f"theorem {short} (",
                             f"theorem {short} (_extra : False) (")
                try:
                    self.rejected(name)
                finally:
                    (self.root / "verification/Claims.lean").write_text(source)

    def test_gf02_definition_is_not_a_theorem(self):
        self.replace("Claims.lean", "theorem concave", "def concave")
        with self.assertRaisesRegex(ValueError, "Definition `concave` is a proposition"):
            self.check()
        # Opaque declarations reach the kind audit; ordinary definitions fail the earlier linter.
        self.replace("Claims.lean", "def concave", "opaque concave")
        with self.assertRaisesRegex(ValueError, "Missing theorem declaration"):
            self.check()

    def test_wrong_mixture_example(self):
        self.replace("Examples.lean", "(1 / 3, 4)", "(1 / 3, 5)")
        with self.assertRaisesRegex(ValueError, "Examples"):
            self.check()


    def test_missing_gf03_declarations(self):
        source = (self.root / "verification/Claims.lean").read_text()
        for name in GF03_NAMES:
            with self.subTest(theorem=name):
                short = name.rsplit(".", 1)[1]
                self.replace("Claims.lean", f"theorem {short}", f"theorem renamed_{short}")
                try:
                    self.rejected(name)
                finally:
                    (self.root / "verification/Claims.lean").write_text(source)

    def test_gf03_false_preconditions(self):
        source = (self.root / "verification/Claims.lean").read_text()
        for name in GF03_NAMES:
            with self.subTest(theorem=name):
                short = name.rsplit(".", 1)[1]
                self.replace("Claims.lean", f"theorem {short} (",
                             f"theorem {short} (_extra : False) (")
                try:
                    self.rejected(name)
                finally:
                    (self.root / "verification/Claims.lean").write_text(source)

    def test_gf03_opaque_is_not_a_theorem(self):
        self.replace("Claims.lean", "theorem invalid_input_rejected", "opaque invalid_input_rejected")
        with self.assertRaisesRegex(ValueError, "Missing theorem declaration"):
            self.check()

    def test_gf03_policy_mutations(self):
        mutations = [
            ("ObservationSpec.lean", "members.eraseDups", "members.reverse.eraseDups.reverse"),
            ("Impl/Observation.lean",
             "(matched rows members).filterMap (fun row => (row.cells[sample]?).bind Value.observed)",
             "((matched rows members).filterMap (fun row => (row.cells[sample]?).bind Value.observed)).filter (fun x => decide (0 < x))"),
            ("ObservationSpec.lean", "| .finite x => some x\n  | _ => none",
             "| .finite x => some x\n  | .na | .nan => some 0\n  | _ => none"),
            ("Impl/Observation.lean", "if accepts p (declared members).length xs.length",
             "if accepts p (matched rows members).length xs.length"),
            ("Impl/Observation.lean", "decide (p.minCoverage.number <=", "decide (p.minCoverage.number <"),
            ("Impl/Observation.lean", "r.cells.all validValue", "true"),
            ("Impl/Observation.lean", "decide (m.den = 1)", "decide (1 <= m.den)"),
            ("Impl/Observation.lean", "sets.filter (fun g => decide (2 <= (matched rows g.members).length))",
             "sets.filter (fun g => decide (1 <= (matched rows g.members).length))"),
            ("Impl/Observation.lean", "(m : Rat) / (d : Rat)", "(m : Rat) / ((d : Rat) + 1)"),
            ("ObservationSpec.lean", "stored.getD (.finite 0)", "stored.getD .na"),
            ("Impl/Observation.lean", "if validate i then .ok (output i) else .error ()",
             "if validate i then .ok (output i) else .ok (.scores [])"),
        ]
        for path, old, new in mutations:
            with self.subTest(path=path, mutation=old):
                target = self.root / "verification" / path
                source = target.read_text()
                self.replace(path, old, new)
                try:
                    with self.assertRaisesRegex(ValueError, "Proof.Observation|Claims|Examples"):
                        self.check()
                finally:
                    target.write_text(source)

    def test_wrong_observation_example(self):
        self.replace("Examples.lean",
                     'cellScore {} observationRows [some "A", some "B", some "C"] 1 = some (3 / 2)',
                     'cellScore {} observationRows [some "A", some "B", some "C"] 1 = some 2')
        with self.assertRaisesRegex(ValueError, "Examples"):
            self.check()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, help="GeneFunnel publication with installed Lean dependencies")
    args, rest = parser.parse_known_args()
    PROJECT = args.project.resolve() if args.project else None
    unittest.main(argv=[sys.argv[0], *rest])
