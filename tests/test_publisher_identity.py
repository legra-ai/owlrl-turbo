"""Release tags use the existing App that may tag workflow-bearing commits."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_release_tag_checkout_uses_the_scoped_release_writer():
    publish = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())["jobs"]["publish"]
    steps = publish["steps"]
    writers = [step for step in steps if step.get("id") == "writer"]
    assert len(writers) == 1
    writer = writers[0]
    assert writer["uses"].startswith("actions/create-github-app-token@")
    assert writer["with"] == {
        "app-id": "${{ secrets.RELEASE_WRITER_APP_ID }}",
        "private-key": "${{ secrets.RELEASE_WRITER_APP_KEY }}",
        "owner": "${{ github.repository_owner }}",
        "repositories": "${{ github.event.repository.name }}",
        "permission-contents": "write",
        "permission-workflows": "write",
    }
    checkout = next(step for step in steps if step.get("uses", "").startswith("actions/checkout@"))
    assert checkout["with"]["token"] == "${{ steps.writer.outputs.token }}"
    assert checkout["with"]["ref"] == "${{ needs.prepare.outputs.revision }}"
    tag = next(step for step in steps if "tag-tested-release@" in step.get("uses", ""))
    assert steps.index(writer) < steps.index(checkout) < steps.index(tag)
    assert tag["with"]["manifest-kind"] == "uv"
    assert tag["with"]["tag-format"] == "pep440"
    assert publish["env"]["GH_TOKEN"] == "${{ github.token }}"


def test_releases_publish_automatically_as_patches():
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    jobs = workflow["jobs"]
    assert "inputs" not in (workflow[True]["workflow_dispatch"] or {})
    assert jobs["publish"]["if"] == (
        "github.ref == 'refs/heads/main' && needs.prepare.outputs.release == 'true'"
    )
    for name in ("plan", "prepare"):
        release = next(s for s in jobs[name]["steps"] if s.get("id") == "release")
        assert "prepare-cargo-release@" in release["uses"]
        assert release["with"]["release-bump"] == "patch"
        assert release["with"]["manifest-kind"] == "uv"
        assert release["with"]["tag-format"] == "pep440"
    assert jobs["prepare"]["needs"] == ["plan", "approve-release"]


def test_github_release_is_created_and_published_by_the_release_writer():
    """GITHUB_TOKEN may not release a revision with other workflow files."""
    publish_job = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())["jobs"]["publish"]
    steps = publish_job["steps"]
    token = "${{ steps.writer.outputs.token }}"

    create = [s for s in steps if s.get("uses", "").startswith("softprops/action-gh-release@")]
    assert [step["with"].get("token") for step in create] == [token]

    publish = [s for s in steps if "gh release edit" in s.get("run", "")]
    assert [step.get("env", {}).get("GH_TOKEN") for step in publish] == [token]
