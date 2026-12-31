"""A name as the destination of the classes means what it means in owlrl.

Every program runs in its own process with the start-up aliases on, as after an ordinary
installation, and off, where owlrl and RDFLib are the originals.
"""

import subprocess
import sys
from pathlib import Path

import pytest
import rdflib
from rdflib import RDF, RDFS, BNode, URIRef
from rdflib_turbo import Dataset
from test_import_alias import PTH, alias_env

from owlrl_turbo import expand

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


def test_expand_takes_a_name_for_a_graph_of_rdflib_only_with_the_aliases():
    code = """
import owlrl_turbo
graph = rdflib.Graph()
filled(graph)
try:
    result = owlrl_turbo.expand(graph, inference="rdfs", destination="urn:x")
except ValueError as error:
    print(error)
else:
    other = rdflib.Graph(store=result.store, identifier=URIRef("urn:x"))
    print(len(graph), len(result), len(other))
"""
    [refused] = run(code, aliases=False)
    assert "requires a Dataset" in refused
    # With them, `rdflib.Graph` makes a graph of rdflib-turbo.
    assert run(code, aliases=True) == ["2 2 6"]


def test_a_conjunctive_graph_is_an_error_as_the_readme_says():
    code = """
try:
    owlrl.RDFS_Semantics(rdflib.ConjunctiveGraph(), False, False)
except NotImplementedError as error:
    print(error)
"""
    assert run(code, aliases=True) == ["Convert context-aware graphs to rdflib.Dataset first"]
    assert run(code, aliases=False) == []


PAIRS = {
    "itself": "(data, data)",
    "its default graph": "(data, data.default_graph)",
    "another view of the store": "(data, rdflib.Dataset(store=data.store))",
    "the dataset of the default graph": "(data.default_graph, data)",
    "the dataset of a named graph": "(data.graph(URIRef('urn:g')), data)",
}


@pytest.mark.parametrize("union", (False, True))
@pytest.mark.parametrize("pair", PAIRS)
def test_a_dataset_as_destination_gets_the_inferences_in_its_default_graph(pair, union):
    code = f"""
for mode in (owlrl.RDFS_Semantics, owlrl.OWLRL_Semantics, owlrl.RDFS_OWLRL_Semantics):
    for named in (False, True):
        data = rdflib.Dataset(default_union={union})
        filled(data.default_graph)
        if named:
            filled(data.graph(URIRef("urn:g"))).add(
                (URIRef("urn:D"), RDFS.subClassOf, URIRef("urn:E")))
        source, destination = {PAIRS[pair]}
        for again in range(2):
            owlrl.DeductiveClosure(mode).expand(source, destination)
            print(len(data), len(data.default_graph), len(data.graph(URIRef("urn:g"))))
        print(data.default_union, sorted(row[:3] for row in data.quads()))
        assert {{str(graph.identifier) for graph in data.graphs()}} == {{
            str(data.default_graph.identifier), "urn:g"}}
"""
    result = run(code, aliases=True)
    assert result == run(code, aliases=False)
    assert len(result) == 18


def test_a_dataset_on_another_store_is_refused():
    code = """
for source in (rdflib.Dataset(), rdflib.Graph()):
    target = rdflib.Dataset()
    try:
        closure.expand(source, target)
    except ValueError as error:
        print("same" in str(error), "store" in str(error), len(target))
"""
    assert run(code, aliases=True) == run(code, aliases=False) == ["True True 0"] * 2


@pytest.mark.parametrize("inplace", (False, True))
@pytest.mark.parametrize("whole", (False, True))
def test_expand_with_a_dataset_as_destination_uses_its_default_graph(whole, inplace):
    data = Dataset()
    data.add((URIRef("urn:C"), RDFS.subClassOf, URIRef("urn:D")))
    data.add((URIRef("urn:x"), RDF.type, URIRef("urn:C")))
    source = data if whole else data.default_graph
    result = expand(source, inference="rdfs", inplace=inplace, destination=data)
    assert len(result.default_graph if whole else result) == 12
    assert len(data) == len(data.default_graph) == (12 if inplace else 2)


@pytest.mark.parametrize("inplace", (False, True))
@pytest.mark.parametrize(
    ("choose", "name"),
    [
        (lambda data: data, "urn:x-rdflib:default"),
        (lambda data: data.default_graph, "urn:x-rdflib:default"),
        (lambda data: rdflib.Dataset(store=data.store), "urn:x-rdflib:default"),
        (lambda data: data.graph(URIRef("urn:g")), "urn:g"),
        (lambda data: data.graph(BNode("g")), "g"),
    ],
    ids=["itself", "its default graph", "another view", "a named graph", "a blank name"],
)
def test_expand_of_a_dataset_of_rdflib_takes_its_graphs_as_destination(choose, name, inplace):
    data = rdflib.Dataset()
    data.default_graph.add((URIRef("urn:C"), RDFS.subClassOf, URIRef("urn:D")))
    data.default_graph.add((URIRef("urn:x"), RDF.type, URIRef("urn:C")))
    result = expand(data, inference="rdfs", inplace=inplace, destination=choose(data))
    assert (result is data) is inplace
    graphs = {str(graph.identifier): graph for graph in result.graphs() if len(graph)}
    assert set(graphs) == {"urn:x-rdflib:default", name}
    assert (URIRef("urn:x"), RDF.type, URIRef("urn:D")) in graphs[name]
    assert len(graphs["urn:x-rdflib:default"]) == (12 if name.endswith("default") else 2)
    assert inplace or len(list(data.quads())) == 2


def test_expand_of_a_dataset_of_rdflib_refuses_a_destination_on_another_store():
    data = rdflib.Dataset()
    for destination in (rdflib.Dataset(), rdflib.Graph()):
        with pytest.raises(ValueError, match=r"must share the same (backing|native) store"):
            expand(data, destination=destination)
