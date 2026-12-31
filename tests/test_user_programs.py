"""Ordinary programs print the same with the start-up aliases on and off."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

PTH = (Path(__file__).resolve().parents[1] / "src/owlrl_turbo_alias.pth").read_text()
SWITCHES = ("OWLRL_TURBO_ALIAS", "RDFLIB_TURBO_ALIAS", "PYSHACL_TURBO_ALIAS", "TURBO_ALIAS")
DATA = '''
import rdflib, owlrl
from rdflib import OWL, RDF, RDFS, Dataset, Graph, Namespace
EX = Namespace("http://example.org/")
TEXT = """@prefix : <http://example.org/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
:Dog rdfs:subClassOf :Animal . :rex a :Dog ; :near :tom .
:near a owl:SymmetricProperty . :tom owl:sameAs :thomas .
"""
graph = Graph().parse(data=TEXT, format="turtle")
'''
PROGRAMS = {
    "classes of RDFS, then a query": """
owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(graph)
print(sorted(str(row.c) for row in graph.query("SELECT ?c { :rex a ?c }", initNs={"": EX})))
""",
    "OWL 2 RL, then every way to look": """
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(graph)
print((EX.thomas, EX.near, EX.rex) in graph, graph.value(EX.thomas, OWL.sameAs) is not None)
print(sorted(graph.objects(EX.rex, EX.near)), len(graph))
""",
    "both rule sets with axioms": """
closure = owlrl.DeductiveClosure(
    owlrl.RDFS_OWLRL_Semantics, axiomatic_triples=True, datatype_axioms=True
)
closure.expand(graph)
print(len(graph), (EX.rex, RDF.type, OWL.Thing) in graph)
""",
    "a class of the user": """
class Mine(owlrl.RDFS_Semantics):
    pass
print(issubclass(Mine, owlrl.RDFS_Semantics), isinstance(graph, rdflib.Graph))
owlrl.RDFS_Semantics(graph, False, False).closure()
print((EX.rex, RDF.type, EX.Animal) in graph)
""",
    "a dataset with a named graph": """
data = Dataset()
data.graph(EX.g).parse(data=TEXT, format="turtle")
owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(data.graph(EX.g))
print((EX.rex, RDF.type, EX.Animal) in data.graph(EX.g), len(data.graph(EX.g)))
""",
    "a sorted file of the result": """
owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(graph)
print("\\n".join(sorted(graph.serialize(format="nt").splitlines())))
""",
}


def output(program, switches):
    environment = {name: value for name, value in os.environ.items() if name not in SWITCHES}
    completed = subprocess.run(
        # An editable installation has no .pth file: run its line first.
        [sys.executable, "-W", "ignore", "-c", PTH + DATA + program],
        capture_output=True,
        text=True,
        env={**environment, **switches},
        timeout=120,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    return completed.stdout


@pytest.mark.parametrize("program", PROGRAMS.values(), ids=PROGRAMS)
def test_a_program_prints_the_same_with_the_aliases_on_and_off(program):
    kinds = "\nprint(rdflib.Graph.__module__, getattr(owlrl, '__turbo__', False))"
    on = output(program + kinds, {}).splitlines()
    off = output(program + kinds, {"TURBO_ALIAS": "0"}).splitlines()
    assert (on.pop(), off.pop()) == ("rdflib_turbo._alias True", "rdflib.graph False")
    assert on == off and on
