"""What a type checker sees when a program calls expand. mypy checks this file; it never runs."""

from typing import assert_type

import rdflib
import rdflib_turbo

from owlrl_turbo import expand


def check_the_result_has_the_type_of_the_input(
    graph: rdflib_turbo.Graph,
    dataset: rdflib_turbo.Dataset,
    store_dataset: rdflib_turbo.StoreDataset,
    rdflib_graph: rdflib.Graph,
    rdflib_dataset: rdflib.Dataset,
) -> None:
    assert_type(expand(graph), rdflib_turbo.Graph)
    assert_type(expand(dataset, destination="urn:example:output"), rdflib_turbo.Dataset)
    assert_type(expand(store_dataset), rdflib_turbo.StoreDataset)
    assert_type(expand(rdflib_graph), rdflib.Graph)
    assert_type(expand(rdflib_dataset, destination="urn:example:output"), rdflib.Dataset)
    assert_type(expand(rdflib_dataset, destination=rdflib_dataset), rdflib.Dataset)
