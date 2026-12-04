# Releases

The sibling repositories are /Users/jgeluk/Work/pyshacl-turbo, rdflib-turbo and
owlrl-turbo, with public repositories under legra-ai. Original code has the same
MIT OR Apache-2.0 license and owner review/signature conventions. Scoped
Conventional Commit headers are checked locally and on PRs. Dependabot checks
Cargo (where applicable), Python and Actions dependencies daily.

ci.yml is the only PyPI publisher. Successful releasable main changes publish
automatically; a manual workflow dispatch and the daily schedule resume the same
path. PRs validate without publishing.

The shared legra-ai/github-actions release planner (`prepare-cargo-release`) and
tested tagger (`tag-tested-release`) are pinned in ci.yml and run with
`manifest-kind: uv` and `tag-format: pep440`. A read-only `plan` job computes the
proposed version from all commits since the latest `v*` tag; on main the
repository-scoped release-writer App records the verified version commit
(`pyproject.toml` and `uv.lock`, via `uv version`) with an expected-head guard.
Every test, build and publication checks out the exact revision returned by
preparation. Releasable changes advance the alpha candidate: `0.2.0a3` becomes
`0.2.0a4`, tag `v0.2.0a4`. Documentation, style and CI-only changes do not
independently publish. Changing the intended version or channel is an explicit
manifest change.

## Release policy

This repository is in alpha. Every release is a patch release, features and
breaking changes included: planning and preparation both use
`release-bump: patch`, so releases publish automatically and the
`approve-release` job passes without a review. Keep breaking-change markers
accurate. A minor or major release happens only when the owner explicitly calls
for one; never request one.

The pipeline tests installed wheels, checks metadata and native behavior,
builds wheels from the source archive, retains the exact tested artifacts in
a draft GitHub prerelease whose notes are the generated changelog, and verifies
registry SHA-256 identities. Retries restore the original archives and upload
only missing files. Failures leave the GitHub release in draft. No local PyPI
upload bypass is used.

Configure the initial pending trusted publisher in PyPI with:

- Project: owlrl-turbo
- GitHub owner: legra-ai
- Repository: owlrl-turbo
- Workflow: ci.yml
- Environment: pypi

The pypi GitHub environment permits main only. The first successful upload
creates the PyPI project. A pending publisher alone does not reserve its name.

Installed-wheel verification revalidates registry metadata with uv add --refresh.
An earlier cached project index can omit a just-published exact runtime dependency,
even after registry publication succeeds. A local HTTP-index regression first
reproduces that cache transition, then requires the installer to fetch the new
index and install the declared version. Missing dependencies remain hard errors;
there is no retry or alternate dependency source in the installer.


Source distributions and wheels are built with `uv build`, including native
manylinux builds inside the platform containers. Publication uses `uv publish`
with the existing trusted publisher and PEP 740 attestations for the original
tested archives. Normal development uses `uv sync --locked --extra test` and
`uv run --locked --extra test`; no pip interface or tox environment is used.
