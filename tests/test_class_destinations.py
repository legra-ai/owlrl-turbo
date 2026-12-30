"""A name as the destination of the classes means what it means in owlrl.

Every program runs in its own process with the start-up aliases on, as after an ordinary
installation, and off, where owlrl and RDFLib are the originals.
"""

import subprocess
import sys
from pathlib import Path

import pytest
from test_import_alias import PTH, alias_env

RDFLIB_HOOK = "import rdflib_turbo_alias; rdflib_turbo_alias.install()\n"
SETUP = """
import owlrl, rdflib
from rdflib import BNode, Literal, RDF, RDFS, URIRef
on = hasattr(owlrl, "__turbo__")
assert on is hasattr(rdflib, "__turbo__")
def filled(graph):
    graph.add((URIRef("urn:C"), RDFS.subClassOf, URIRef("urn:D")))
    graph.add((URIRef("urn:x"), RDF.type, URIRef("urn:C")))
    return graph
closure = owlrl.DeductiveClosure(owlrl.RDFS_Semantics)
"""
NAMES = ["'urn:out'", "URIRef('urn:out')", "BNode('out')", "Literal('urn:out')"]


def run(code, aliases):
    switches = {} if aliases else {"TURBO_ALIAS": "0"}
    done = subprocess.run(
        [sys.executable, "-c", RDFLIB_HOOK + PTH + SETUP + code],
        capture_output=True,
        text=True,
        env=alias_env(**switches),
        timeout=120,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return done.stdout.splitlines()


@pytest.mark.parametrize("name", NAMES)
def test_a_single_graph_refuses_a_named_destination_with_the_text_of_owlrl(name):
    code = f"""
graph = filled(rdflib.Graph())
for start in (lambda: closure.expand(graph, {name}),
              lambda: owlrl.RDFS_Semantics(graph, False, False, destination={name})):
    try:
        start()
    except ValueError as error:
        print(error)
print(len(graph), on)
"""
    *ours, ours_end = run(code, aliases=True)
    *original, original_end = run(code, aliases=False)
    assert (ours_end, original_end) == ("2 True", "2 False")
    assert len(ours) == len(original) == 2
    for mine, theirs in zip(ours, original, strict=True):
        assert mine.startswith(theirs)
        assert mine.endswith("in the README of owlrl-turbo.")


@pytest.mark.parametrize("name", NAMES)
def test_a_dataset_takes_a_named_destination_like_owlrl(name):
    code = f"""
data = rdflib.Dataset()
filled(data.default_graph)
closure.expand(data, {name})
for graph in sorted(data.graphs(), key=lambda graph: str(graph.identifier)):
    print(type(graph.identifier).__name__, graph.identifier, len(graph))
    if len(graph) > 2:
        print(sorted(graph))
"""
    result = run(code, aliases=True)
    assert result == run(code, aliases=False)
    assert len(result) == 3


def test_the_example_in_the_readme_finds_the_inferences():
    readme = (Path(__file__).parents[1] / "README.md").read_text("utf-8")
    _, section = readme.split("### A destination for a single graph\n")
    code = section.split("```python\n")[1].split("```")[0] + "print(len(result))\n"
    code += "copy = owlrl_turbo.expand(graph, inference='rdfs', destination='urn:new')\n"
    code += "print(len(Graph(store=copy.store, identifier=URIRef('urn:new'))))\n"
    assert run(code, aliases=True) == run(code, aliases=False) == ["6", "6"]


def test_a_conjunctive_graph_is_an_error_as_the_readme_says():
    code = """
try:
    owlrl.RDFS_Semantics(rdflib.ConjunctiveGraph(), False, False)
except NotImplementedError as error:
    print(error)
"""
    assert run(code, aliases=True) == ["Convert context-aware graphs to rdflib.Dataset first"]
    assert run(code, aliases=False) == []
