#!/usr/bin/env python3
"""Positive and negative controls for the project-specific package boundary."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("boundaries", Path(__file__).with_name("check-boundaries.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class Boundaries(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def put(self, name, text="package content\n"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return name

    def test_conventional_content_and_citations(self):
        files = [self.put("DESCRIPTION"), self.put("R/score.R"),
                 self.put("inst/SCIENTIFIC_SPEC.md", "Method from a thesis. https://doi.org/example\n"),
                 self.put("data-raw/build.R"), self.put("tests/testthat/test-score.R")]
        self.assertEqual(module.inspect_files(self.root, files), [])

    def test_publication_directory_rejected(self):
        self.assertTrue(module.inspect_files(self.root, [self.put("publication/article.Rmd")]))

    def test_nested_agent_file_rejected(self):
        self.assertTrue(module.inspect_files(self.root, [self.put("inst/AGENTS.md")]))

    def test_reference_rejected_without_target(self):
        file = self.put("README.md", "See publication/article.html.\n")
        self.assertTrue(module.inspect_files(self.root, [file]))

    def test_ignore_rule_is_not_separation(self):
        file = self.put(".gitignore", "/publication/cache/\n")
        self.assertTrue(module.inspect_files(self.root, [file]))

    def test_relative_links(self):
        target = self.put("vignettes/example.Rmd")
        readme = self.put("README.md", "[Guide](vignettes/example.Rmd)\n")
        self.assertEqual(module.inspect_files(self.root, [target, readme]), [])
        self.put(readme, "[Paper](../other/article.html)\n")
        self.assertTrue(module.inspect_files(self.root, [readme]))
        self.put(readme, "[Missing](vignettes/missing.Rmd)\n")
        self.assertTrue(module.inspect_files(self.root, [readme]))

    def test_symlink_rejected(self):
        self.put("R/score.R")
        try:
            (self.root / "R/link.R").symlink_to("score.R")
        except OSError:
            self.skipTest("Symlink creation needs platform permission")
        self.assertTrue(module.inspect_files(self.root, ["R/link.R"]))

    def test_case_only_collision(self):
        files = [self.put("R/score.R"), self.put("R/Score.R")]
        self.assertTrue(module.inspect_files(self.root, files))

    def test_file_size(self):
        file = self.put("inst/extdata/large.csv")
        with (self.root / file).open("wb") as handle:
            handle.truncate(5_000_001)
        self.assertTrue(module.inspect_files(self.root, [file]))

    def test_deleted_file_and_path_escape(self):
        self.assertEqual(module.inspect_files(self.root, ["publication/removed.Rmd"]), [])
        self.assertTrue(module.inspect_files(self.root, ["../outside.R"]))


if __name__ == "__main__":
    unittest.main()
