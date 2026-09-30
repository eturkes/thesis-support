#!/usr/bin/env python3
"""GF-03 registry controls; run before and after extending the GF-02 backend."""
from pathlib import Path
import tempfile
import unittest
import proof_backend as backend

GF03_NAMES = [
    "GeneFunnel.Claims.declared_first_occurrences",
    "GeneFunnel.Claims.exact_member_matching",
    "GeneFunnel.Claims.observation_selection",
    "GeneFunnel.Claims.missing_zero_distinction",
    "GeneFunnel.Claims.observation_count_bounds",
    "GeneFunnel.Claims.retention_order",
    "GeneFunnel.Claims.coverage_acceptance",
    "GeneFunnel.Claims.selected_admissible",
    "GeneFunnel.Claims.policy_score_eq_spec",
    "GeneFunnel.Claims.validation_iff",
    "GeneFunnel.Claims.invalid_input_rejected",
    "GeneFunnel.Claims.valid_input_output",
    "GeneFunnel.Claims.cell_locality",
    "GeneFunnel.Claims.stricter_policy_masks_only",
]

class GF03Registry(unittest.TestCase):
    def test_complete_observation_registry(self):
        self.assertEqual(list(backend.THEOREM_TYPES)[10:], GF03_NAMES)
        self.assertEqual(backend.OBLIGATION_THEOREMS.get("GF-03"), GF03_NAMES)

    def test_observation_sources_are_freshly_compiled(self):
        for module in ["Impl.Observation", "Proof.Observation"]:
            self.assertIn(module, backend.MODULES)
        for example in ["GeneFunnel.Examples.observation_checks", "GeneFunnel.Examples.validation_checks"]:
            self.assertIn(example, backend.EXAMPLES)

    def test_observation_spec_import_boundary(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for module in backend.MODULES:
                path = root / (module.replace(".", "/") + ".lean")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("import Mathlib.Data.Rat.Defs\n")
            for name in ["lean-toolchain", "lakefile.toml", "lake-manifest.json", "CONTRACT.md", "status.json"]:
                (root / name).write_text("fixture\n")
            path = root / "ObservationSpec.lean"
            path.write_text("import Spec\n")
            backend.source_snapshot(root)
            for dependency in ["Impl.Kernel", "Proof.Equivalence"]:
                path.write_text(f"import {dependency}\n")
                with self.subTest(dependency=dependency), self.assertRaisesRegex(ValueError, "independent"):
                    backend.source_snapshot(root)

    def test_observation_types_kinds_and_axioms_are_audited(self):
        audit = backend.audit_source()
        for name in GF03_NAMES:
            with self.subTest(theorem=name):
                self.assertIn(f"#check ({name} : ", audit)
                self.assertIn(f"#print axioms {name}", audit)
                self.assertIn(f"env.find? `{name}", audit)

if __name__ == "__main__":
    unittest.main()
