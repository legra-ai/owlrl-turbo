# Coverage badges

Successful main-branch CI and daily scheduled runs supply the measured
[coverage report](https://legra-ai.github.io/owlrl-turbo/coverage/) and the
badges. The public report identifies its measured source revision and date.

`grapharch.yml` is the only workflow that publishes to GitHub Pages, because each
publication replaces the whole site. It runs after a change on main, daily, and
after each successful package CI run on main. It puts the documentation at the
root, the report at `coverage/` and `reports/`, and the badge files at the root.
`scripts/coverage_snapshot.py` selects the measurements of the latest successful
package CI run on main, so failed checks leave the last successful snapshot. If
the documentation or the snapshot is missing, the published site stays as it is.
Pull requests assemble the same site as an artifact and never publish it.

Python line and branch badges cover owlrl-turbo's own Python package, with 100%
required in CI. The Rust badges explicitly describe the shared rdflib-turbo
runtime. This project has no separate Rust implementation.

Its coverage job checks out an explicit rdflib-turbo source revision, builds an
instrumented native wheel and runs both the runtime's tests and this checkout's
OWL-RL integration suite. The combined native counters produce the shared-runtime
Rust line/region/function badges. Percentages are not summed. The publisher
requires the recorded OWL-RL revision to match the checkout that passed CI.

With the three repositories as siblings, `make test-rust-coverage` delegates to
the runtime harness. See
[the runtime methodology](https://github.com/legra-ai/rdflib-turbo/blob/main/docs/native-coverage.md).
Rust branch coverage, dependency/vendored-patch coverage and standards
conformance remain unmeasured by these badges.


The pinned runtime includes standalone Rust boundary tests as well as Python
integration tests. They exercise malformed lists, atomic inference failures,
exact keys, graph contexts and poisoned locks. Its datatype parser also carries
the shared gMonthDay leap-day correction. Unexecuted invariant/error regions
remain visible in the measured denominator; this update does not change the
badge scope or assign synthetic coverage.
