# ADR 0016: Do not copy the bugs of owlrl

Status: Accepted

owlrl-turbo gives the results of [owlrl](https://github.com/RDFLib/OWL-RL), the
Python package whose interface it offers, except where owlrl has a bug. A result of
owlrl is a bug when both conditions hold:

- it is wrong by the [OWL 2 RL](https://www.w3.org/TR/owl2-profiles/#OWL_2_RL) or
  RDFS rule, or by the datatype, that it stands for, and
- owlrl's own code or documentation says that this case should work.

Everything else is behavior, also when it looks odd, and owlrl-turbo has the same
behavior. When the intent of owlrl isn't clear, the result counts as behavior.

## Why

Code that moves from owlrl to owlrl-turbo relies on how owlrl works, so owlrl-turbo
doesn't choose its own semantics. A bug is different: owlrl itself promises another
result, and a copy of the bug gives users wrong conclusions about their data. The
second condition keeps a difference of opinion about a rule from becoming a
correction.

## Deliberate exception

The [lexical space](https://www.w3.org/TR/xmlschema11-2/#dt-lexical-space) of a
datatype is the set of its valid texts. A literal is invalid when its text isn't in
that set. The texts `inf`, `-inf` and `nan`, in exactly this spelling, are valid as
`xsd:double` and `xsd:float`, although XML Schema doesn't have them. RDFLib writes
the valid `INF`, `-INF` and `NaN` that way when it reads a file, and then nothing
tells them apart.

## Consequences

- Each correction is an intentional entry in the
  [divergence ledger](../../tests/divergences.toml), the closed list of differences
  between the closures of both packages. A difference that isn't in the ledger is a
  failure.
- Each bug has a case that runs in both packages. It requires the right result from
  owlrl-turbo and the wrong one from owlrl, so an owlrl release without the bug
  shows up.
- [Bugs of owlrl that owlrl-turbo doesn't have](../owlrl-bugs.md) has the evidence
  for each bug and the behavior that stays.
- rdflib-turbo has the rules, so the same results hold for `inference` in
  pyshacl-turbo. [ADR 0095 of rdflib-turbo](https://github.com/legra-ai/rdflib-turbo/blob/main/docs/adr/0095-do-not-copy-owlrl-bugs.md)
  has the decision for the rules.
- The `owl:hasKey` results in ADR
  [0001](0001-inference-contract.md), [0005](0005-deductive-closure-facade.md),
  [0006](0006-native-axiomatic-options.md) and
  [0007](0007-native-inference-diagnostics.md) follow from this rule.
