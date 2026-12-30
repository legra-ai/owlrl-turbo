"""owlrl-turbo does not carry over the bugs of owlrl (ADR 0016).

Every case records three things: the small input, what owlrl 7.6.2 gives, and what
its own code or documentation says that it should give. The owlrl half runs the
original, so a release of owlrl that repairs a bug shows up here.
"""

from __future__ import annotations

import decimal
from dataclasses import dataclass, field
from importlib.metadata import version
from itertools import combinations

import owlrl
import pytest
from owlrl_reference import pinned_owlrl
from rdflib import OWL, RDF, RDFS, XSD, Graph, Literal, Namespace, URIRef

import owlrl_turbo

EX = Namespace("urn:")
ERR = Namespace("http://www.daml.org/2002/03/agents/agent-ont#")
PREFIXES = """
@prefix : <urn:> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
"""

Fact = tuple[object, URIRef, object]


def different(left: str, right: str) -> str:
    return (
        "'sameAs' and 'AllDifferent' cannot be used on the same subject-object "
        f"pair: (urn:{left}, urn:{right})"
    )


def shared(left: str, right: str) -> str:
    return (
        "Disjoint properties in an 'AllDisjointProperties' are not really disjoint: "
        f"(urn:x, urn:{left},urn:y) and (urn:x,urn:{right},urn:y)"
    )


def lexical(value: str, datatype: URIRef) -> str:
    return f"Lexical value of the literal '{value}' does not match its datatype ({datatype})"


@dataclass(frozen=True)
class Outcome:
    """The messages, and which of the case's facts the closure holds."""

    messages: frozenset[str] = frozenset()
    facts: frozenset[Fact] = frozenset()
    raises: type[Exception] | None = None


@dataclass(frozen=True)
class Case:
    name: str
    graph: Graph
    facts: tuple[Fact, ...]
    original: Outcome
    right: Outcome
    semantics: str = "OWLRL_Semantics"
    options: dict[str, bool] = field(default_factory=dict)

    def run(self, package) -> Outcome:
        graph = Graph()
        for statement in self.graph:
            graph.add(statement)
        closure = package.DeductiveClosure(getattr(package, self.semantics), **self.options)
        try:
            closure.expand(graph)
        except Exception as failure:
            return Outcome(raises=type(failure))
        return Outcome(
            frozenset(str(message) for message in graph.objects(None, ERR.error)),
            frozenset(fact for fact in self.facts if fact in graph),
        )


def turtle(text: str) -> Graph:
    return Graph().parse(data=PREFIXES + text, format="turtle")


def literal(value: str, datatype: URIRef) -> Literal:
    return Literal(value, datatype=datatype, normalize=False)


def list_cases():
    for prop in ("members", "distinctMembers"):
        for members in [("a",), ("a", "b"), ("a", "b", "c")]:
            for left, right in list(combinations(members, 2)) or [("a", "a")]:
                found = frozenset({different(left, right)} if left != right else ())
                yield Case(
                    f"{prop}-{''.join(members)}-{left}{right}",
                    turtle(
                        f"[] a owl:AllDifferent; owl:{prop} "
                        f"({' '.join(':' + m for m in members)}) . "
                        f":{left} owl:sameAs :{right} ."
                    ),
                    (),
                    Outcome(frozenset() if right == members[-1] else found),
                    Outcome(found),
                )
    for members in [("p", "q"), ("p", "q", "r")]:
        for left, right in combinations(members, 2):
            found = frozenset({shared(left, right)})
            yield Case(
                f"disjoint-properties-{''.join(members)}-{left}{right}",
                turtle(
                    "[] a owl:AllDisjointProperties; owl:members "
                    f"({' '.join(':' + m for m in members)}) . :x :{left} :y; :{right} :y ."
                ),
                (),
                Outcome(frozenset() if right == members[-1] else found),
                Outcome(found),
            )


def incomplete_list_cases():
    """owlrl uses the members that it finds where the rule needs all of them."""
    one, two = "rdf:first :1", "rdf:first :2"
    shapes = {
        "no-rest": f":l {one} .",
        "no-first-in-the-last-cell": f":l {one}; rdf:rest :m . :m rdf:rest rdf:nil .",
        "no-nil": f":l {one}; rdf:rest :m . :m {two} .",
        "complete": f":l {one}; rdf:rest :m . :m {two}; rdf:rest rdf:nil .",
    }
    rules = {
        "intersectionOf": (
            ":E owl:intersectionOf :l . :x a :1, :2 .",
            (EX.x, RDF.type, EX.E),
        ),
        "hasKey": (
            ":C owl:hasKey :l . :x a :C; :1 7; :2 8 . :y a :C; :1 7; :2 8 .",
            (EX.x, OWL.sameAs, EX.y),
        ),
        "propertyChainAxiom": (
            ":r owl:propertyChainAxiom :l . :x :1 :y . :y :2 :z .",
            (EX.x, EX.r, EX.z),
        ),
    }
    for rule, (axiom, conclusion) in rules.items():
        for shape, cells in shapes.items():
            fact = conclusion
            if rule == "propertyChainAxiom" and ":2" not in cells:
                fact = (EX.x, EX.r, EX.y)
            found = Outcome(facts=frozenset({fact}))
            yield Case(
                f"{rule}-{shape}",
                turtle(f"{axiom} {cells}"),
                (fact,),
                found,
                found if shape == "complete" else Outcome(),
            )
    # Behaviour that stays: a loop ends the closure, in every rule that reads the list.
    loop = Outcome(raises=ValueError)
    for axiom in (
        *(f":E owl:{name} :l ." for name in ("intersectionOf", "unionOf", "oneOf")),
        ":C owl:hasKey :l . :x a :C .",
        ":r owl:propertyChainAxiom :l .",
        "[] a owl:AllDifferent; owl:members :l .",
    ):
        cells = f":l {one}; rdf:rest :m . :m {two}; rdf:rest :l ."
        yield Case(f"loop-{axiom.split()[1]}", turtle(f"{axiom} {cells}"), (), loop, loop)


def key_cases():
    def person(name: str, *values: int) -> str:
        pairs = "; ".join(f":k{i} {value}" for i, value in enumerate(values))
        return f":{name} a :C; {pairs} . "

    for count in (1, 2, 3):
        keys = " ".join(f":k{i}" for i in range(count))
        same = (1,) * count
        other = (*same[:-1], 2)
        facts = ((EX.a, OWL.sameAs, EX.b), (EX.a, OWL.sameAs, EX.c))
        yield Case(
            f"key-of-{count}",
            turtle(
                f":C owl:hasKey ({keys}) . "
                + person("a", *same)
                + person("b", *other)
                + person("c", *same)
            ),
            facts,
            Outcome(facts=frozenset(facts)),
            Outcome(facts=frozenset(facts[1:])),
        )


def lexical_cases():
    reported, accepted = True, False
    crash = decimal.InvalidOperation
    for value, datatype, original, right in [
        ("0.0E0", XSD.double, reported, accepted),
        ("-0", XSD.float, reported, accepted),
        ("INF", XSD.double, reported, accepted),
        ("-INF", XSD.float, reported, accepted),
        ("NaN", XSD.double, reported, accepted),
        ("1E400", XSD.double, reported, accepted),
        ("inf", XSD.double, reported, accepted),
        ("-inf", XSD.float, reported, accepted),
        ("nan", XSD.double, reported, accepted),
        ("Inf", XSD.double, reported, reported),
        ("infinity", XSD.float, reported, reported),
        ("NAN", XSD.double, reported, reported),
        ("1E-60", XSD.float, reported, accepted),
        ("", XSD.normalizedString, reported, accepted),
        ("", XSD.hexBinary, reported, accepted),
        ("", XSD.base64Binary, reported, accepted),
        ("AA AA", XSD.base64Binary, reported, accepted),
        ("?x", XSD.anyURI, reported, accepted),
        ("x", XSD.anyURI, accepted, accepted),
        (":a", XSD.anyURI, reported, reported),
        ("%zz", XSD.anyURI, reported, reported),
        ("http://[", XSD.anyURI, reported, reported),
        ("24:00:00", XSD.time, reported, accepted),
        ("2020-01-01T24:00:00", XSD.dateTime, reported, accepted),
        ("2020-01-01T00:00:00.1234567", XSD.dateTime, reported, accepted),
        ("12020-01-01", XSD.date, reported, accepted),
        ("0000-01-01", XSD.date, reported, accepted),
        ("-0001-01-01", XSD.date, reported, accepted),
        ("two <b>words</b>", RDF.XMLLiteral, reported, accepted),
        ("1_0", XSD.integer, accepted, reported),
        (" 1 ", XSD.integer, accepted, reported),
        ("\u0661", XSD.integer, accepted, reported),
        ("1_0", XSD.double, accepted, reported),
        ("NaN", XSD.decimal, accepted, reported),
        ("TRUE", XSD.boolean, accepted, reported),
        ("abc", XSD.hexBinary, accepted, reported),
        ("abcd", XSD.hexBinary, accepted, accepted),
        ("QQ===", XSD.base64Binary, accepted, reported),
        ("QR==", XSD.base64Binary, accepted, reported),
        ("2020-1-1", XSD.date, accepted, reported),
        ("1:00:00", XSD.time, accepted, reported),
        ("2020-01-01T00:00:00.5junk", XSD.dateTime, accepted, reported),
        ("12:00:00.5junk", XSD.time, accepted, reported),
        ("12:00:00+99:00", XSD.time, accepted, reported),
        ("abc", XSD.decimal, crash, reported),
        ("", XSD.dateTime, IndexError, reported),
        ("", XSD.date, IndexError, reported),
        ("", XSD.time, IndexError, reported),
    ]:
        graph = Graph()
        graph.add((EX.x, EX.p, literal(value, datatype)))
        message = frozenset({lexical(value, datatype)})

        def outcome(result, message=message) -> Outcome:
            if isinstance(result, type):
                return Outcome(raises=result)
            return Outcome(message if result else frozenset())

        name = f"lexical-{datatype.rsplit('#')[1]}-{value!a}"
        yield Case(name, graph, (), outcome(original), outcome(right))


def datatype_cases():
    alias = ((EX.a, RDF.type, RDFS.Datatype), (EX.a, RDF.type, XSD.decimal))
    yield Case(
        "alias-of-a-literal-is-no-datatype",
        turtle(':a owl:sameAs "7"^^xsd:integer .'),
        alias,
        Outcome(facts=frozenset(alias)),
        Outcome(facts=frozenset(alias[1:])),
    )
    chain = (
        (EX.a, RDF.type, RDFS.Datatype),
        (EX.b, RDF.type, RDFS.Datatype),
        (EX.b, RDF.type, XSD.integer),
    )
    yield Case(
        "alias-of-a-typed-thing-is-no-datatype",
        turtle(":a a xsd:integer . :b owl:sameAs :a ."),
        chain,
        Outcome(facts=frozenset(chain)),
        Outcome(facts=frozenset(chain[2:])),
    )
    token = literal("1a", XSD.NMTOKEN)
    graph = Graph()
    graph.add((EX.x, EX.p, token))
    typed = ((token, RDF.type, XSD.Name), (token, RDF.type, XSD.token))
    yield Case(
        "nmtoken-is-no-name",
        graph,
        typed,
        Outcome(facts=frozenset(typed)),
        Outcome(facts=frozenset(typed[1:])),
    )
    types = tuple(
        (XSD[name], RDF.type, RDFS.Datatype)
        for name in ("positiveInteger", "nonNegativeInteger", "negativeInteger")
    )
    yield Case(
        "datatype-axioms-name-both-missing-integer-types",
        turtle(":x :p :y ."),
        types,
        Outcome(facts=frozenset(types[:1])),
        Outcome(facts=frozenset(types)),
        "RDFS_Semantics",
        {"datatype_axioms": True},
    )


def container_cases():
    members = tuple((RDF[f"_{i}"], RDF.type, RDFS.ContainerMembershipProperty) for i in range(1, 5))
    for name, text, original, right in [
        ("one", ":s rdf:_1 :a .", 1, 1),
        ("two-containers", ":s rdf:_1 :a . :t rdf:_1 :b .", 2, 1),
        ("gap", ":s rdf:_1 :a; rdf:_3 :b .", 1, 3),
        ("without-the-first", ":s rdf:_2 :b .", 0, 2),
    ]:
        for semantics in ("RDFS_Semantics", "RDFS_OWLRL_Semantics"):
            yield Case(
                f"container-{name}-{semantics}",
                turtle(text),
                members,
                Outcome(facts=frozenset(members[:original])),
                Outcome(facts=frozenset(members[:right])),
                semantics,
                {"axiomatic_triples": True},
            )


def message_cases():
    message = "Violation of complementarity for classes urn:A and urn:B on element "
    yield Case(
        "complement-names-the-element",
        turtle(":A owl:complementOf :B . :x a :A, :B ."),
        (),
        Outcome(frozenset({message + "urn:B"})),
        Outcome(frozenset({message + "urn:x"})),
    )


CASES = [
    *list_cases(),
    *incomplete_list_cases(),
    *key_cases(),
    *lexical_cases(),
    *datatype_cases(),
    *container_cases(),
    *message_cases(),
]
each_case = pytest.mark.parametrize("case", CASES, ids=[case.name for case in CASES])


@each_case
def test_owlrl_turbo_gives_what_owlrl_documents(case):
    assert case.run(owlrl_turbo) == case.right


@pytest.mark.needs_original(reason="compares with owlrl itself")
@each_case
def test_the_original_still_gives_the_recorded_result(case):
    if version("owlrl") != pinned_owlrl():
        pytest.skip(f"installed owlrl {version('owlrl')} is not the pinned reference")
    assert case.run(owlrl) == case.original


@pytest.mark.parametrize("datatype", ["double", "float"])
@pytest.mark.parametrize("value", ["INF", "-INF", "+INF", "NaN"])
def test_non_finite_numbers_that_rdflib_read_from_a_file_are_valid(value, datatype):
    """RDFLib changes these texts to inf, -inf and nan, which XML Schema doesn't have.

    With its start-up alias on, rdflib-turbo keeps them as they are in the file.
    """
    graph = turtle(f':x :p "{value}"^^xsd:{datatype} .')
    assert {str(item) for item in graph.objects()} <= {"inf", "-inf", "nan", value}
    owlrl_turbo.DeductiveClosure(owlrl_turbo.OWLRL_Semantics).expand(graph)
    assert not set(graph.objects(None, ERR.error))
