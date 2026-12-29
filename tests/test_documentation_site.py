"""One workflow publishes the documentation, the coverage report and the badges."""

import importlib.util
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github/workflows"
SITE = "https://legra-ai.github.io/owlrl-turbo/"


def script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def coverage_and_documentation(tmp_path):
    coverage, documentation = tmp_path / "coverage-site", tmp_path / "documentation"
    (coverage / "reports/html").mkdir(parents=True)
    (coverage / "reports/html/index.html").write_text("measured report")
    (coverage / "index.html").write_text(
        '<img src="rust-lines.svg"><a href="reports/html/index.html">Rust</a>'
    )
    (coverage / "rust-lines.svg").write_text("measured badge")
    (coverage / "rust-lines.json").write_text('{"message":"94.1%"}')
    (documentation / "docs").mkdir(parents=True)
    (documentation / "index.html").write_text("documentation home")
    (documentation / "docs/index.html").write_text("a page")
    (documentation / "search-index.json").write_text("[]")
    return coverage, documentation


def test_the_report_moves_below_the_documentation_and_the_badges_stay(tmp_path):
    site, documentation = coverage_and_documentation(tmp_path)
    script("documentation_site").assemble(documentation, site)
    assert (site / "index.html").read_text() == "documentation home"
    assert (site / "docs/index.html").read_text() == "a page"
    assert (site / "search-index.json").read_text() == "[]"
    assert (site / "rust-lines.json").read_text() == '{"message":"94.1%"}'
    assert (site / "rust-lines.svg").read_text() == "measured badge"
    report = (site / "coverage/index.html").read_text()
    links = re.findall(r'(?:src|href)="([^"]+)"', report)
    assert links == ["../rust-lines.svg", "../reports/html/index.html"]
    assert all((site / "coverage" / link).is_file() for link in links)


@pytest.mark.parametrize("name", ["reports", "coverage", "rust-lines.json", "rust-lines.svg"])
def test_the_documentation_cannot_replace_measurements(tmp_path, name):
    site, documentation = coverage_and_documentation(tmp_path)
    (documentation / name).mkdir()
    before = (site / "index.html").read_text()
    with pytest.raises(ValueError, match="reserved"):
        script("documentation_site").assemble(documentation, site)
    assert (site / "index.html").read_text() == before


def run(identifier, **changes):
    return {
        "id": identifier,
        "event": "push",
        "head_branch": "main",
        "conclusion": "success",
        **changes,
    }


def test_the_coverage_is_that_of_the_latest_successful_measured_run_on_main():
    select = script("coverage_snapshot").select
    others = [
        run(6, conclusion="failure"),
        run(5, event="pull_request"),
        run(4, head_branch="feature"),
        run(3),
    ]
    measured = {1, 2, 4, 5, 6}.__contains__
    assert select([*others, run(2, event="schedule"), run(1)], measured) == 2
    with pytest.raises(ValueError, match="successful main"):
        select(others, measured)


def workflow(name):
    loaded = yaml.safe_load((WORKFLOWS / name).read_text())
    return loaded, loaded.get("on", loaded.get(True))


def test_only_the_documentation_workflow_publishes_the_site():
    publishers = [
        path.name for path in WORKFLOWS.iterdir() if "actions/deploy-pages@" in path.read_text()
    ]
    assert publishers == ["grapharch.yml"]


def test_pull_requests_assemble_the_site_without_publishing_it():
    loaded, events = workflow("grapharch.yml")
    jobs = loaded["jobs"]
    assert "pull_request" in events
    assert "if" not in jobs["site"]
    assert jobs["deploy"]["if"] == (
        "github.ref == 'refs/heads/main' && github.event_name != 'pull_request'"
    )
    assert loaded["permissions"] == {"contents": "read"}
    assert "pages" not in jobs["site"]["permissions"]
    assert "permissions" not in jobs["documentation"]


def test_new_coverage_refreshes_the_site_and_a_failed_run_replaces_nothing():
    loaded, events = workflow("grapharch.yml")
    package_ci, _ = workflow("ci.yml")
    assert events["workflow_run"] == {
        "workflows": [package_ci["name"]],
        "types": ["completed"],
        "branches": ["main"],
    }
    assert "workflow_run.conclusion == 'success'" in loaded["jobs"]["documentation"]["if"]
    # A waiting publication would be cancelled by a later run of the same group.
    assert "workflow_run.conclusion != 'success' && github.run_id" in loaded["concurrency"]["group"]


def test_links_to_the_report_lead_to_its_new_address():
    readme = (ROOT / "README.md").read_text()
    badges = re.findall(r"endpoint\?url=(\S+?)&style=flat\)\]\(([^)]+)\)", readme)
    assert len(badges) == 5
    prefix = SITE.replace(":", "%3A").replace("/", "%2F")
    for endpoint, target in badges:
        assert re.fullmatch(re.escape(prefix) + r"[a-z]+-[a-z]+\.json", endpoint)
        assert target == SITE + "coverage/"
    assert f"({SITE}coverage/)" in (ROOT / "docs/native-coverage.md").read_text()
