# owlrl-turbo

[![PyPI](https://img.shields.io/pypi/v/owlrl-turbo?style=flat)](https://pypi.org/project/owlrl-turbo/)
[![Tests and wheels](https://img.shields.io/github/actions/workflow/status/legra-ai/owlrl-turbo/ci.yml?branch=main&label=Tests%20and%20wheels&logo=github&style=flat)](https://github.com/legra-ai/owlrl-turbo/actions/workflows/ci.yml)
[![Python line coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Flegra-ai.github.io%2Fowlrl-turbo%2Fpython-lines.json&style=flat)](https://legra-ai.github.io/owlrl-turbo/coverage/)
[![Python branch coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Flegra-ai.github.io%2Fowlrl-turbo%2Fpython-branches.json&style=flat)](https://legra-ai.github.io/owlrl-turbo/coverage/)
[![Shared runtime Rust line coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Flegra-ai.github.io%2Fowlrl-turbo%2Frust-lines.json&style=flat)](https://legra-ai.github.io/owlrl-turbo/coverage/)
[![Shared runtime Rust region coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Flegra-ai.github.io%2Fowlrl-turbo%2Frust-regions.json&style=flat)](https://legra-ai.github.io/owlrl-turbo/coverage/)
[![Shared runtime Rust function coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Flegra-ai.github.io%2Fowlrl-turbo%2Frust-functions.json&style=flat)](https://legra-ai.github.io/owlrl-turbo/coverage/)

## Performance

### RDFS and OWL-RL inference

**8×–34× faster than OWL-RL** computing the closure of an already parsed dataset,
with the complete closure identical, including generalized RDF statements.

| Inference | OWL-RL (ms) | owlrl-turbo (ms) | Speedup | OWL-RL peak (MiB) | Turbo peak (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: |
| RDFS · 100 nodes | 49.70 | 5.35 | **9.3×** | 50.27 | 79.75 |
| OWL-RL · 100 nodes | 127.48 | 15.24 | **8.4×** | 50.28 | 81.41 |
| RDFS · 1,000 nodes | 521.69 | 39.87 | **13.1×** | 56.61 | 83.46 |
| OWL-RL · 1,000 nodes | 872.36 | 93.75 | **9.3×** | 58.14 | 85.15 |
| RDFS · 10,000 nodes | 16,064.32 | 477.11 | **33.7×** | 156.83 | 128.93 |
| OWL-RL · 10,000 nodes | 8,998.39 | 1,069.52 | **8.4×** | 165.65 | 129.01 |

OWL-RL expands a copy of the input with `DeductiveClosure(...).expand()`;
owlrl-turbo calls `expand(dataset, inference=...)` in its default copy mode, which
leaves the input unchanged. owlrl-turbo uses **more peak memory at 100 and 1,000
nodes** and **18–22% less at 10,000 nodes**.

Measured **17 December 2026** on a GitHub-hosted Ubuntu 24.04 x86-64 runner
(Intel Xeon 6975P-C, 4 vCPUs), CPython **3.15.2**, uv **0.13.7**. Originals:
**RDFLib 7.6.0 / OWL-RL 7.6.2 / pySHACL 0.40.2**. Turbo: **rdflib-turbo 0.2.4 /
owlrl-turbo 0.2.1 / pyshacl-turbo 0.10.27**. Each arm installs registry wheels
in its own isolated uv project. Times are medians of seven calls after one warmup;
inputs are rebuilt outside the timer. Peak memory is the median whole-process RSS
of three separate cold processes, including imports and retained results. Every
speedup requires complete, stable output equality with the original package.
These synthetic fixtures do not establish universal speedups.
See [all samples](https://github.com/legra-ai/pyshacl-turbo/blob/main/benchmarks/published-phases-2026-12-17.md),
[the raw evidence](https://github.com/legra-ai/pyshacl-turbo/raw/refs/heads/main/benchmarks/published-phases-2026-12-17.json.gz)
and [the measured run](https://github.com/legra-ai/pyshacl-turbo/actions/runs/49954772015).

### With the other turbo packages

owlrl-turbo infers directly on the native dataset of
[rdflib-turbo](https://github.com/legra-ai/rdflib-turbo#performance), which
parses 6–12× and runs SPARQL 4–13× faster than RDFLib.
[pyshacl-turbo](https://github.com/legra-ai/pyshacl-turbo#performance) validates
such a dataset 5.2–90× faster than pySHACL on
[five realistic Core shape sets](https://github.com/legra-ai/pyshacl-turbo/blob/main/benchmarks/realistic-validation.md), and 238–378× faster on
SPARQL constraints (CPU time, rdflib-turbo 0.2.13 with pyshacl-turbo 0.10.31).
Measurements of all three used together
— load, infer and validate on one shared dataset — are in
[rdflib-turbo's whole-stack comparison](https://github.com/legra-ai/rdflib-turbo#load-infer-and-validate).

## Overview

Native RDFS and OWL-RL materialization for Python. Uses the
shared exact-term dataset runtime provided by rdflib-turbo, with native inference
extracted from pyshacl-turbo. There is no runtime dependency on Python owlrl or
pyshacl-turbo and no Python inference fallback.

Companion turbo projects: [pyshacl-turbo](https://github.com/legra-ai/pyshacl-turbo) and
[rdflib-turbo](https://github.com/legra-ai/rdflib-turbo).

```sh
uv add owlrl-turbo==0.2.0a3
```

```python
from rdflib_turbo import Dataset
from owlrl_turbo import expand

source = Dataset().parse(data='''
    @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
    <urn:Person> rdfs:subClassOf <urn:Agent> .
    <urn:alice> a <urn:Person> .
''')
expanded = expand(source, inference="rdfs")
assert bool(expanded.query('ASK { <urn:alice> a <urn:Agent> }'))
assert len(source) == 2  # the default leaves the source unchanged

# Reuse the existing dataset handle and commit only on successful inference.
expand(source, inference="owlrl", inplace=True)
```

With rdflib-turbo's shared-validation release and the matching pyshacl-turbo
release, pass `source` directly to `pyshacl_turbo.validate(source,
shacl_graph=...)`. This retains the dataset used above; only the report becomes
an RDFLib graph. The canonical [version benchmarks](https://github.com/legra-ai/pyshacl-turbo/blob/main/benchmarks/releases.md)
compare this pipeline against the three original Python libraries and historical
turbo releases. Exact wheels, dependency locks, raw timings and RSS are retained.

`expand(graph, inference="owlrl", inplace=False, destination=None)` accepts
rdflib_turbo.Dataset or RDFLib Graph/Dataset. Modes are rdfs, owlrl and both.
The return value has the input kind. Native inputs remain native between calls;
RDFLib inputs require one copy into the native runtime. Inplace calls stream only
changed rows back; nonmutating calls explicitly export their independent result.
RDFLib namespaces and blank-node identities are preserved. Named input contexts
are retained. RDFLib Dataset inference defaults to urn:owlrl-turbo:inference;
use destination to choose the output graph for Dataset inputs: its name, one of the graphs of
the Dataset, or the Dataset itself for its default graph.

Native operations release the GIL and hold a dataset lock throughout execution.
Inference commits only after successful native execution. Errors leave the source
unchanged. RDFLib inplace commits occur after native success, using RDFLib's normal
mutation API; external RDFLib stores do not acquire a new transaction guarantee.

## Drop-in for `import owlrl`

Installing owlrl-turbo makes existing owlrl code run natively without edits,
even when the real `owlrl` distribution is installed too:

```python
import owlrl
from rdflib import Graph

graph = Graph().parse("ontology.ttl")
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(graph)
assert owlrl.__turbo__  # True only when owlrl-turbo serves the import
```

A start-up hook in the wheel (`owlrl_turbo_alias.pth`, standard library only,
under 1 ms per interpreter start) points `import owlrl` and its submodules at
`owlrl_turbo.compat`, which mirrors owlrl 7.6.2's natively implemented names:
`DeductiveClosure`, the three semantics classes (also at `owlrl.RDFSClosure`,
`owlrl.OWLRL` and `owlrl.CombinedClosure`), `return_closure_class`,
`interpret_owl_imports` and the format constants. `owlrl.__version__` is the
mirrored `7.6.2`; `owlrl.__turbo_version__` is owlrl-turbo's. Other owlrl
modules raise `owlrl_turbo_alias.TurboAliasError`, and `OWLRL_Extension`,
`OWLRL_Extension_Trimming` and `convert_graph` raise an `AttributeError`
naming the switch, never a mixture of the two packages. owlrl ships no
commands, so there are none to mirror. Turn the alias off with:

```sh
OWLRL_TURBO_ALIAS=0 python app.py   # this package only
TURBO_ALIAS=0 python app.py         # every turbo package's alias
```

`0`, `false`, `no` and `off` turn an alias off. `import owlrl_turbo` keeps
working unchanged. See
[ADR 0014](https://github.com/legra-ai/owlrl-turbo/blob/main/docs/adr/0014-owlrl-import-alias.md).

This is **not a complete drop-in owlrl replacement**. A limited DeductiveClosure
class interface supports native axiomatic and datatype-axiom options. Custom Python rule
hooks and OWL-RL extensions
and complete inconsistency diagnostics are not exposed. Inference initialization
follows pyshacl-turbo's pinned modes. Full OWL-RL conformance and output parity
are not claimed.

Programmatic inference retains generalized RDF terms, including literal subjects.
Strict document formats retain their own syntax contracts. Explicit
`interpret_owl_imports` parsing is separate from closure execution. The canonical Dataset and streaming writeback
source integration still requires coordinated installed-wheel acceptance; see
[ADR 0011](docs/adr/0011-stream-private-inference-changes.md).

For SHACL with matching shared-runtime releases, pass the native dataset directly
to `pyshacl_turbo.validate()`. Explicit `expanded.to_rdflib()` conversion copies the
dataset. Requires Python 3.11+; rdflib-turbo supplies the native platform wheel or
builds its extension from source.

MIT OR Apache-2.0. Copyright 2026 DataRoad Inc, Delaware, USA, trading as Legra.

## Where the result differs from owlrl

owlrl-turbo gives what owlrl gives, except where owlrl has a bug: its result is
wrong, and its own code or documentation says that the case should work.

| Your data | owlrl 7.6.2 | owlrl-turbo |
| --- | --- | --- |
| `owl:hasKey`, and only the last key value differs | makes the two things the same | keeps them apart |
| `owl:AllDifferent`, and the last member is the same as another one | no error | error |
| `owl:AllDisjointProperties`, and the last property overlaps with another one | no error | error |
| Something is in a class and in its complement | the error names the class | the error names the thing |
| A list that is cut off, in `owl:intersectionOf`, `owl:hasKey` or `owl:propertyChainAxiom` | conclusions from the members that are there | no conclusion that needs the whole list |
| `:a owl:sameAs 7` | `:a` becomes a datatype | `:a` doesn't become a datatype |
| An invalid `xsd:decimal`, an empty date or time | the closure stops with an exception | error message in the result |
| `0.0`, `INF` or `NaN` as `xsd:double`, an empty `xsd:hexBinary`, the time `24:00:00` | reported as invalid | valid, as in XML Schema |
| `inf`, `-inf` or `nan` as `xsd:double` or `xsd:float` | reported as invalid | valid, a deliberate exception: XML Schema doesn't have them, but RDFLib writes `INF` and `NaN` that way when it reads a file |
| `1_0` or ` 1 ` as `xsd:integer`, `abc` as `xsd:hexBinary` | valid | reported as invalid, as in XML Schema |
| An `xsd:NMTOKEN` such as `1a` | also an `xsd:Name` | an `xsd:token`, not an `xsd:Name` |
| RDFS closure with `datatype_axioms` | `xsd:nonNegativeInteger` and `xsd:negativeInteger` missing | present |
| `axiomatic_triples` with `rdf:_1` and `rdf:_3` | describes `rdf:_1` only | describes `rdf:_1` to `rdf:_3` |

Some invalid literals aren't reported:

- `xsd:gYear`, `xsd:gYearMonth`, `xsd:gMonth`, `xsd:gDay`, `xsd:gMonthDay` and
  `xsd:duration` are never checked, and an RDFS closure checks no literals. This
  is as in owlrl.
- RDFLib replaces some texts by valid ones when it creates a literal. `"1_0"` as
  `xsd:integer` becomes `10`, `"junk"` as `xsd:boolean` becomes `false`, and `"!"`
  as `xsd:base64Binary` becomes an empty text. A Dataset, Graph or Store of
  rdflib-turbo keeps the text that it reads itself, and it is reported. RDFLib keeps
  most of these texts too with `rdflib.NORMALIZE_LITERALS = False`.

What is only unusual in owlrl stays the same.
[ADR 0016](https://github.com/legra-ai/owlrl-turbo/blob/main/docs/adr/0016-do-not-copy-owlrl-bugs.md)
has the rule, and
[Bugs of owlrl](https://github.com/legra-ai/owlrl-turbo/blob/main/docs/owlrl-bugs.md)
has the evidence for each bug and the list of behaviour that stays.

## Reference closure parity

Each OWL 2 RL rule family (equality, property, class, class-axiom, schema and
datatype rules, plus inconsistency cases) and the RDFS rules have a small
N-Triples fixture in `tests/owlrl-corpus/`. Their frozen reference closures in
`tests/owlrl-goldens/` were produced offline by the exactly pinned owlrl in
`tools/owlrl-goldens/`, so the comparison never depends on the installed owlrl.
Every statement in a fixture's symmetric difference must match one kind in the
closed [divergence ledger](tests/divergences.toml): an unlisted kind fails, and
so does a ledgered kind that no longer occurs. A separate drift test checks that
the installed owlrl still reproduces the goldens.

<!-- owlrl-divergence-ledger:start -->
![owlrl reference closures](https://img.shields.io/badge/owlrl%20goldens-22%2F29%20exact-yellow?style=flat)

**22 of 29 reference fixtures match owlrl 7.6.2 exactly; 6 ledgered differences remain.**

| Kind | Rule | Status | Fixtures |
| --- | --- | --- | --- |
| `haskey-all-properties` | prp-key | intentional | `owlrl-prp-haskey` |
| `list-last-member` | eq-diff2, eq-diff3, prp-adp | intentional | `owlrl-eq-alldifferent-last`, `owlrl-prp-alldisjoint-last` |
| `complement-element` | cls-com | intentional | `owlrl-cls-inconsistent` |
| `lexical-validity` | dt-not-type | intentional | `owlrl-dt-lexical-inconsistent` |
| `literal-alias` | dt-type1 | intentional | `owlrl-dt-literal-alias` |
| `nmtoken-hierarchy` | dt-type2 | intentional | `owlrl-dt-nmtoken` |
<!-- owlrl-divergence-ledger:end -->

Regenerate the goldens with `gmake goldens` and this summary with
`gmake divergence-readme`.

An rdflib-turbo graph with N3 formulas or variables raises `NotImplementedError`, and an
RDFLib graph with them raises `TypeError`. owlrl expands such graphs.

## Development

Development uses native uv project commands and the committed `uv.lock`.
Run `make dev` to sync the project and test tools, then `make check`. Add or update
Python dependencies with `uv add`; run Ruff, mypy and pytest through `uv run`.
Build wheels and source distributions with `uv build`. The coverage and release
harnesses create isolated uv projects and install the exact built wheels.

The [shared companion-project benchmark suite](https://github.com/legra-ai/pyshacl-turbo/blob/main/benchmarks/companions.md)
compares the three turbo projects with their reference packages, including RDFS,
OWL-RL, native/RDFLib conversion and complete SHACL pipelines. With the three
repositories as siblings, run `make benchmark-companions`. Measurements use pinned
published wheels and separate timing and peak RSS workers.

Use `make dev` and `make check`. Releases are published only by the
verified GitHub Actions workflow; see [release instructions](docs/releasing.md).

Install rdflib-turbo first, then install this project with its test extra and run
`uv run --locked --extra test pytest`. Tests compare complete closures on bounded fixtures and exercise source
mutation, malformed inputs, standard RDF output and a pyshacl-turbo pipeline.

### Coverage

Coverage badges update from successful main-branch CI measurements, including the
daily scheduled run. Python lines and branches are separate; Rust badges measure
owned native source exercised by Rust and Python integration tests.
The Rust badges cover the shared rdflib-turbo runtime, including this project's tests.

CI requires 100% measured Python package line and branch coverage. Coverage is
separate from full API compatibility and standards conformance.

Rust coverage of the shared runtime is measured by
[rdflib-turbo's native coverage harness](https://github.com/legra-ai/rdflib-turbo/blob/main/docs/native-coverage.md),
including this project's Python integration tests against an instrumented native
wheel. With sibling checkouts, run `make test-rust-coverage`. owlrl-turbo has no
separate Rust implementation; the shared-runtime result is not a Python coverage
percentage or a conformance claim.

### A destination for a single graph

The classes raise `ValueError` for a name as the destination of a single graph, as in owlrl.
Give a `Dataset` as the source, or call `expand` for an rdflib-turbo `Graph`. The inferences
go to another graph of the same store, so read them there:

```python
import owlrl_turbo
from rdflib import RDF, RDFS, URIRef
from rdflib_turbo import Graph

graph = Graph()
graph.add((URIRef("urn:C"), RDFS.subClassOf, URIRef("urn:D")))
graph.add((URIRef("urn:x"), RDF.type, URIRef("urn:C")))

owlrl_turbo.expand(graph, inference="rdfs", destination="urn:out", inplace=True)
result = Graph(store=graph.store, identifier=URIRef("urn:out"))
assert (URIRef("urn:x"), RDF.type, URIRef("urn:D")) in result
assert len(graph) == 2  # unchanged
```

Without `inplace=True`, `expand` works on a copy and returns it. Use the `store` of that
copy then: `graph.store` doesn't have the inferences.

| Source | owlrl | owlrl-turbo |
| --- | --- | --- |
| RDFLib `ConjunctiveGraph`, which RDFLib has deprecated | Accepts it | Raises `NotImplementedError`: convert it to a `Dataset` first |

### owlrl class interface (limited compatibility)

```python
from owlrl_turbo import DeductiveClosure, OWLRL_Semantics

DeductiveClosure(OWLRL_Semantics).expand(graph)  # mutates graph; returns None
```

`RDFS_Semantics` and `RDFS_OWLRL_Semantics` are also available. Default
constructor settings use native inference. RDFLib graphs use explicit conversion;
native Dataset inputs retain their handle. Both `axiomatic_triples` and
`datatype_axioms` are forwarded to the native runtime by class and functional
entry points. `improved_datatypes=False` is accepted for the built-in semantics;
closure execution never changes RDFLib process-global converters. Custom rule
classes and process-global datatype switches are not yet implemented and raise
explicit errors. This remains a limited compatibility
facade with the standard-RDF/hasKey boundaries described in
[ADR 0005](docs/adr/0005-deductive-closure-facade.md).

The axiom options, diagnostic history and native copy/closure APIs require
published `rdflib-turbo>=0.2.1`. Distinct ordinary Graph source and destination
endpoints must share one backing Store; unrelated contexts are not captured.
As in owlrl, the classes take a name as the destination only for a Dataset; `expand`
also takes one for an rdflib-turbo `Graph`: see
[A destination for a single graph](#a-destination-for-a-single-graph). A Dataset as the
destination means its default graph, for the classes and for `expand`, with an rdflib-turbo and
with an RDFLib Dataset.
CI installs the exact minimum from the public
registry and tests both RDFLib closure and independent native Graph expansion.
Candidate-provider testing uses a separate explicit exact-wheel override.

## Shameless plugs

Other open-source tools for RDF that we work on:

- [Triplify](https://ekgf.org/triplify/) turns CSV files, spreadsheets and other data dumps into RDF, without a mapping first.
- [GraphArch](https://ekgf.org/grapharch/) makes a documentation website or PDF from an ontology, SHACL shapes or a knowledge graph.
- [graphfmt](https://ekgf.org/graphfmt/) formats graph files so that a small change is a small diff, and converts them to other formats.
- [inference-engine](https://legra-ai.github.io/inference-engine/) finds what follows from your data with RDFS, OWL 2 RL and your own rules in SPARQL 1.2 RL, and checks it with SHACL 1.2, from the command line, Python or Rust.
