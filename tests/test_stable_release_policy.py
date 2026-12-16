"""Publication versions use three numeric components and automatic patch increments."""

import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class StableReleasePolicyTests(unittest.TestCase):
    def version(self):
        return tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]

    def test_next_publication_has_a_stable_three_component_version(self):
        self.assertRegex(self.version(), r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")

    def test_release_plan_and_preparation_both_use_patch_increments(self):
        workflow = (ROOT / ".github/workflows/ci.yml").read_text()
        self.assertEqual(re.findall(r"release-bump: (\w+)", workflow), ["patch", "patch"])

    def test_lock_matches_the_project_version(self):
        lock = tomllib.loads((ROOT / "uv.lock").read_text())
        package = next(p for p in lock["package"] if p["name"] == "owlrl-turbo")
        self.assertEqual(package["version"], self.version())

    def test_release_status_follows_the_prepared_version(self):
        workflow = (ROOT / ".github/workflows/ci.yml").read_text()
        self.assertIn(
            "prerelease: ${{ contains(needs.prepare.outputs.version, 'a') || "
            "contains(needs.prepare.outputs.version, 'b') || "
            "contains(needs.prepare.outputs.version, 'rc') }}",
            workflow,
        )


if __name__ == "__main__":
    unittest.main()
