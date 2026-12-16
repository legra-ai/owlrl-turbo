"""Keep the provider and validator in one uv resolution, including prereleases."""

from pathlib import Path

import yaml


def test_companions_share_one_version_job_without_semver_filter():
    policy = Path(__file__).resolve().parents[1] / ".github/dependabot.yml"
    updates = yaml.safe_load(policy.read_text())["updates"]
    (uv,) = [job for job in updates if job["package-ecosystem"] == "uv"]
    groups = uv["groups"]
    companions = ["pyshacl-turbo", "rdflib-turbo"]
    assert next(iter(groups)) == "companions"
    assert groups["companions"] == {"applies-to": "version-updates", "patterns": companions}
    assert groups["compatible"]["exclude-patterns"] == companions
    assert groups["security"] == {"applies-to": "security-updates", "patterns": ["*"]}
