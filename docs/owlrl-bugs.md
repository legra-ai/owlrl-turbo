# Bugs of owlrl that owlrl-turbo doesn't have

[ADR 0016](adr/0016-do-not-copy-owlrl-bugs.md) says when a result of owlrl is a bug
and when it is behaviour. This page has the evidence for each bug, the texts that
make a literal invalid, and the behaviour that stays.

## Bugs of owlrl 7.6.2 that owlrl-turbo doesn't have

Each row has a case in `tests/test_owlrl_bugs.py`, which runs both packages.

| Rule | Line | What owlrl does | Its own code or documentation |
| --- | --- | --- | --- |
| prp-key | `OWLRL.py` 613 | never compares the last key property, so different things become the same | comment "RULE prp-key" |
| eq-diff2, eq-diff3 | `OWLRL.py` 425, 427 | never reports the last member of an owl:AllDifferent list | comment "RULES eq-diff2 and eq-diff3"; cax-adc has the complete loop |
| prp-adp | `OWLRL.py` 523 | never reports the last member of an owl:AllDisjointProperties list | comment "RULE prp-adp" |
| cls-com | `OWLRL.py` 690 | names the complement class as the element | the message says "on element" |
| cls-int1, prp-key, prp-spo2 | `OWLRL.py` 118-125 | uses the members that it finds in a list that is cut off or has a cell without rdf:first, so it concludes what the whole list doesn't say | comments "RULE cls-int1", "RULE prp-key" and "RULE prp-spo2"; OWL 2 RL defines the list of these rules up to rdf:nil |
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
rdf:XMLLiteral, RDF 1.1 Concepts decides, and for xsd:anyURI owlrl's own check. Spaces around a number are part of the
text and make it invalid.

As in owlrl, xsd:gYear, xsd:gYearMonth, xsd:gMonth, xsd:gDay, xsd:gMonthDay and
xsd:duration are never checked, and an RDFS closure checks no literals. RDFLib
replaces some invalid texts by valid ones when it creates a literal; the rules then
never see the invalid text.

| owlrl 7.6.2 | Texts |
| --- | --- |
| reports valid literals | zero, `INF` and `NaN` as xsd:double or xsd:float, and numbers beyond their range; an empty xsd:normalizedString, xsd:hexBinary or xsd:base64Binary; xsd:base64Binary with single spaces between the characters, such as `AA AA`; an xsd:anyURI that begins with `?`; `24:00:00`, more than six decimals in a time; years beyond 9999, the year 0000 and negative years |
| accepts invalid literals | `1_0`, ` 1 `, digits of other scripts; `NaN` as xsd:decimal; `TRUE`; an odd number of xsd:hexBinary characters; xsd:base64Binary with wrong padding, such as `QQ===` or `QR==`; dates and times without leading zeros, such as `2020-1-1` or `1:00:00`; text after the decimals of a time; time zones beyond 14 hours |
| ends the closure with an exception | an xsd:decimal that Python can't read; an empty date or time |

For two of these, owlrl's code rejects the text on purpose, and its documentation
names the standard that says otherwise:

- Numbers beyond the range of xsd:double or xsd:float. owlrl checks "upper and
  lower values, as required by xsd" for xsd:double (`DatatypeHandling.py` line 270).
  For xsd:float, its text only speaks of the permitted range. XML Schema has
  no such limits: a larger number is a valid text for infinity, a smaller one for
  zero.
- An xsd:anyURI that begins with `?`. owlrl tests for "the RFC" (line 143). RFC 3986
  allows a relative reference with only a query.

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
- The rules for one member or one pair use the members that are there, also when the
  list is incomplete: cls-int2, scm-int, cls-uni, scm-uni, cls-oo, eq-diff2, eq-diff3,
  prp-adp and cax-adc. Their conclusions hold however the list is completed.
- A list that is a loop ends the closure with a ValueError in every rule that reads it.
  The message of owlrl-turbo names the list.
- `:a`, `%zz` and `http://[` as xsd:anyURI are reported. The RFC doesn't allow them,
  and XML Schema 1.0 and 1.1 differ on the syntax of this datatype.
