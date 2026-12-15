# ADR 0015: Stable patch publication versions

Status: Accepted

Package publication versions contain exactly three numeric components:
`major.minor.patch`. The shared release planner owns version selection through
`ci.yml`; both planning and preparation select `release-bump: patch`. Each new
automatically selected publication increments the patch component, including
features and breaking changes. Scoped Conventional Commits and accurate
breaking-change footers describe the changes without selecting a minor or major
publication. An explicit minor or major version decision uses the release
approval gate.

New versions have no alpha, beta, release-candidate, development, or local suffix.
GitHub release status follows the exact prepared version. Immutable tags and
archives retain their identities. Recovery restores an interrupted publication's
tested archives and version; it does not create another patch. Documentation
deployments that publish no package do not consume package versions.

The package publishes to PyPI through the tested `ci.yml` pipeline. The native
runtime belongs to rdflib-turbo; this policy does not create a crates.io package
or another publisher.
