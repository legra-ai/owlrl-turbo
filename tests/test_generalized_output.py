"""Closures keep the reference's generalized statements whatever rdflib-turbo's default is."""

import inspect

import pytest
import rdflib_turbo
from rdflib import Literal, URIRef
from rdflib.namespace import OWL, RDF, RDFS

import owlrl_turbo

SOURCE = (URIRef("urn:s"), URIRef("urn:p"), Literal("value"))
SAME = (Literal("value"), OWL.sameAs, Literal("value"))


@pytest.fixture(autouse=True, params=list(rdflib_turbo.InferenceOutput))
def runtime_default(request, monkeypatch):
    """Run every test under both possible defaults of the shared runtime."""
    for owner in (rdflib_turbo.Dataset, rdflib_turbo.StoreDataset, rdflib_turbo.Graph):
        infer = inspect.getattr_static(owner, "infer")
        monkeypatch.setitem(infer.__kwdefaults__, "output", request.param)


def closure_class(graph, closure, destination=None):
    owlrl_turbo.DeductiveClosure(closure).expand(graph, destination)
    return graph


def test_native_graph_closure_keeps_literal_subjects():
    graph = rdflib_turbo.Graph()
    graph.add(SOURCE)
    closure_class(graph, owlrl_turbo.OWLRL_Semantics)
    assert SAME in graph


def test_native_dataset_closure_keeps_literal_subjects():
    dataset = rdflib_turbo.StoreDataset()
    dataset.default_graph.add(SOURCE)
    closure_class(dataset, owlrl_turbo.OWLRL_Semantics)
    assert SAME in dataset


def test_converted_graph_keeps_literal_subjects():
    import rdflib

    graph = rdflib.Graph()
    graph.add(SOURCE)
    assert SAME in owlrl_turbo.expand(graph, inference="owlrl", inplace=False)


def test_separate_rdfs_destination_repeats_literal_statements_like_the_reference():
    import rdflib

    dataset = rdflib.Dataset()
    dataset.add(SOURCE)
    dataset.add((SOURCE[0], RDF.type, RDFS.Class))
    expanded = owlrl_turbo.expand(
        dataset, inference="rdfs", destination="urn:inferred", inplace=False
    )
    assert SOURCE in expanded.get_context(URIRef("urn:inferred"))
