# ADR 0016: Do not copy the bugs of owlrl

Status: Accepted; the corrections need the rdflib-turbo release with its ADR 0095

The owner ruled on 2026-12-28: "when the original gives a wrong result and their
own docs or code says that it should be working, then its a bug in the original
right? And we should not carry over that bug then. But if its just how the
original works, then we should."

owlrl-turbo gives what owlrl gives, except where owlrl has a bug. A result is a
bug when both hold:

- it is wrong by the rule or datatype that it stands for, and
- owlrl's own code or documentation says that this case should work.

Everything else is behaviour, also when it looks odd, and stays the same. When
the intent isn't clear, it counts as behaviour.

## Bugs of owlrl 7.6.2 that owlrl-turbo doesn't have

Each row has a case in `tests/test_owlrl_bugs.py`, which runs both packages.

| Rule | Line | What owlrl does | Its own code or documentation |
| --- | --- | --- | --- |
| prp-key | `OWLRL.py` 613 | never compares the last key property, so different things become the same | comment "RULE prp-key" |
| eq-diff2, eq-diff3 | `OWLRL.py` 425, 427 | never reports the last member of an owl:AllDifferent list | comment "RULES eq-diff2 and eq-diff3"; cax-adc has the complete loop |
| prp-adp | `OWLRL.py` 523 | never reports the last member of an owl:AllDisjointProperties list | comment "RULE prp-adp" |
| cls-com | `OWLRL.py` 690 | names the complement class as the element | the message says "on element" |
| dt-type1 | `OWLRL.py` 252-258 | `:a owl:sameAs 7` makes `:a` an rdfs:Datatype | line 199: "The values are arrays of datatypes to which the resource belong" |
| dt-type2 | `XsdDatatypes.py` 147 | puts xsd:NMTOKEN below xsd:Name, so "1a" becomes a name | its axiom table has NMTOKEN below token |
| dt-not-type | `DatatypeHandling.py` | judges a text by what its Python converters accept, see below | "@raise ValueError: invalid ..." on each converter; "as required by xsd" (line 270), "according to the xsd spec" (line 322) |
| datatype axioms | `AxiomaticTriples.py` 144-147 | lists two integer types twice and leaves out xsd:nonNegativeInteger and xsd:negativeInteger; visible in the RDFS closure, because OWL-RL rules add them | the table of subclasses just above has both |
| container axioms | `Closure.py` 149-161 | counts statements and stops at the first gap | line 72: "Maximal index of `rdf:_i` occurrence in the graph" |

Container axioms go up to the largest `rdf:_n` of the graph. When that is above
100,000, only the numbers in the graph are described, because every number adds
four statements.

### Which literals are invalid

For the datatypes that owlrl checks, dt-not-type reports a literal exactly when its
text isn't in the lexical space of its datatype, by XML Schema 1.1 part 2. For
rdf:XMLLiteral, RDF 1.1 Concepts decides. Spaces around a number are part of the
text and make it invalid.

As in owlrl, xsd:gYear, xsd:gYearMonth, xsd:gMonth, xsd:gDay, xsd:gMonthDay and
xsd:duration are never checked, and an RDFS closure checks no literals. RDFLib
replaces some invalid texts by valid ones when it creates a literal; the rules then
never see the invalid text.

| owlrl 7.6.2 | Texts |
| --- | --- |
| reports valid literals | zero, `INF` and `NaN` as xsd:double or xsd:float, and numbers beyond their range; an empty xsd:normalizedString, xsd:hexBinary or xsd:base64Binary; `24:00:00`, more than six decimals in a time, years beyond 9999; an rdf:XMLLiteral with plain text or several elements |
| accepts invalid literals | `1_0`, ` 1 `, digits of other scripts; `NaN` as xsd:decimal; `TRUE`; an odd number of xsd:hexBinary characters; text after the decimals of a time; time zones beyond 14 hours |
| ends the closure with an exception | an xsd:decimal that Python can't read; an empty date or time |

One deliberate exception: exactly `inf`, `-inf` and `nan` are accepted as
xsd:double and xsd:float, though XML Schema doesn't have these texts. RDFLib writes
the valid `INF`, `-INF` and `NaN` that way when it reads a file, and then nothing
tells them apart. Other spellings, such as `Inf` or `infinity`, are reported.

These bugs of owlrl have no counterpart here, because owlrl-turbo doesn't offer
the option or class: time zones west of Greenwich are an hour off and fractions
of a second have the wrong value (`use_improved_datatypes_conversions`), ten
datatypes keep the changed conversion after a closure
(`use_RDFLib_lexical_conversions`), and `OWLRL_Extension` never checks facets
for owl:allValuesFrom.

## Behaviour that stays

- RDFS closures compare literals by their Python value. `true` and `1`, and
  `"chat"@en` and `"chat"@fr`, count as the same value.
- RDFS closures add rdf:type rdfs:Resource in the first round only. The
  documentation calls this an optimization.
- The combined closure doesn't compare literals as the RDFS closure does.
- The same thing twice in one owl:AllDifferent list isn't reported; the code
  excludes this case on purpose.
- An owl:maxQualifiedCardinality other than 0 or 1 has no effect (marked "TODO").
- dt-eq and dt-diff aren't applied; the code says so.

## Consequences

`tests/divergences.toml` lists each corrected result of the reference closures
as intentional, and every other difference still fails. `tests/test_owlrl_bugs.py`
also checks that owlrl still has each bug, so a repaired owlrl release shows up.

The rules are in rdflib-turbo, so `inference=` in pyshacl-turbo has the corrected
results as well. This extends the owl:hasKey correction of ADR 0001, 0005, 0006
and 0007 to all bugs.
