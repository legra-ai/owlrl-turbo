# ADR 0014: Serve `import owlrl` by default through a start-up import alias

Status: Accepted

## Evidence

Every turbo package is a drop-in by default, and the `-turbo` import names are
opt-in. pyshacl-turbo did this for
`import pyshacl` (its ADR 0049, PH-32) and rdflib-turbo for `import rdflib`
(its ADR 0081). This record does the same for `import owlrl` (PH-37).

owlrl-turbo reimplements owlrl's class interface over the native runtime
(ADR 0001), so the pyshacl-turbo pattern applies unchanged: a separate
compatibility package bound to the upstream name. The wheel cannot ship a
top-level `owlrl/` directory, because the real owlrl is commonly installed as
another package's dependency and the two wheels would overwrite each other.

owlrl 7.6.2's wheel installs no console scripts (its `convert_graph` driver is
not exposed as a command), and owlrl-turbo has no command-line interface, so
there are no upstream commands to mirror.

Interpreter start-up with this hook and the rdflib-turbo hook installed beside
the real owlrl and rdflib, CPython 3.13, macOS arm64: `python -c pass` medians
25.3 ms with both hooks and 24.2 ms without them over 80 interleaved pairs;
`-X importtime` attributes a median of 0.73 ms to `owlrl_turbo_alias` when it
is the first hook to import `importlib.util`. The hook loads neither rdflib nor
the native runtime.

## Decision

**Drop-in is the default.** The wheel installs `owlrl_turbo_alias.py`, a
standard-library-only module defining a `sys.meta_path` finder, and
`owlrl_turbo_alias.pth`, whose single line
`import owlrl_turbo_alias; owlrl_turbo_alias.install()` runs when `site`
processes `site-packages`. The finder serves `owlrl` and every `owlrl.<sub>`
from `owlrl_turbo.compat[.<sub>]`, binding the alias to the same module object,
ahead of the path finder so it wins over an installed owlrl.

**Off switch.** `OWLRL_TURBO_ALIAS=0` turns this alias off and `TURBO_ALIAS=0`
turns off every turbo package's alias. `0`, `false`, `no` and `off` (any case)
mean off. The switch is read on every lookup and inherited by subprocesses.
With it off, `import owlrl` is the real owlrl.

**Visible state.** `owlrl.__turbo__ is True` only through the alias.
`owlrl.__version__` is the mirrored owlrl API version, `7.6.2`;
`owlrl.__turbo_version__` is the installed owlrl-turbo version.

**Surface.** `owlrl_turbo.compat` mirrors owlrl 7.6.2 where owlrl-turbo has a
native implementation: `DeductiveClosure`, `RDFS_Semantics`,
`OWLRL_Semantics`, `RDFS_OWLRL_Semantics`, `return_closure_class`,
`interpret_owl_imports` and the `AUTO`, `TURTLE`, `RDFXML`, `JSON` and `RDFA`
constants at the top level, and `owlrl.RDFSClosure.RDFS_Semantics`,
`owlrl.OWLRL.OWLRL_Semantics` and `owlrl.CombinedClosure.RDFS_OWLRL_Semantics`.
Everything else fails explicitly, never by mixing in the real owlrl:

- an owlrl module the compatibility package lacks (`OWLRLExtras`,
  `AxiomaticTriples`, `Closure`, `DatatypeHandling`, `Namespaces`,
  `RestrictedDatatype`, `XsdDatatypes`, `graph_abstraction`) raises
  `owlrl_turbo_alias.TurboAliasError`, an `ImportError` naming both
  distributions and the switch;
- the owlrl top-level names without a native implementation
  (`OWLRL_Extension`, `OWLRL_Extension_Trimming`, `convert_graph`) raise
  `TurboAliasAttributeError`, an `AttributeError` naming the switch;
- behaviour the native classes refuse keeps its existing
  `NotImplementedError` (OWL-RL extensions, custom closure classes, datatype
  conversion switches).

**The turbo packages import base classes from `rdflib.graph`.** With the
rdflib-turbo overlay on, `rdflib.Graph()` builds a native graph. owlrl-turbo
imports `Graph` and `Dataset` from `rdflib.graph`, so its native/ordinary
dispatch and the ordinary graphs it constructs do not depend on either switch.

**Differential gates keep comparing with owlrl.** `tests/conftest.py`, the
Makefile and the workflows set `OWLRL_TURBO_ALIAS=0` and `RDFLIB_TURBO_ALIAS=0`
(and the pySHACL switch), so the drift check runs the real owlrl and the
reference graphs are ordinary rdflib graphs. The alias tests turn the alias on
in subprocesses; one of them measures the closed divergence ledger of PH-14
with every engine call made through `import owlrl` and requires the same
observations and the same exact-golden count. The wheel acceptance run installs
the wheel beside the real owlrl on Linux, macOS and Windows and checks the
installed `.pth` with the alias on and off.

**The suite also runs as in a new installation.** With `TEST_WITH_ALIASES=1` the
aliases of all turbo packages are on. A test that compares with an original package,
or looks inside one, has the marker `needs_original` with its reason, and is left out.
`tests/test_user_programs.py` runs ordinary programs both ways and compares what they
print.

## Consequences

Installing owlrl-turbo changes what `import owlrl` means in that environment,
including inside other packages; detectable through `owlrl.__turbo__` and
reversible with one variable. Code that reaches owlrl APIs owlrl-turbo does not
implement gets a typed error and must turn the alias off. The hook must stay
standard-library-only; interpreters that skip `site` or executable `.pth` lines
do not install the alias.
