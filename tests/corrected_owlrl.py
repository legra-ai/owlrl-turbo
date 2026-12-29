"""owlrl 7.6.2 with the two datatype axioms that its own table misses (ADR 0016).

`RDFS_D_Axiomatic_Triples_types` names two datatypes twice, where the other two
integer types belong. Tests with `datatype_axioms` compare with these classes, so
all other output still has to match the original. The other bugs of owlrl are in
test_owlrl_bugs.py and in the ledger.
"""

import owlrl
from rdflib.namespace import RDF, RDFS, XSD


class CompleteDatatypeAxioms:
    def add_d_axioms(self):
        super().add_d_axioms()
        for name in (XSD.nonNegativeInteger, XSD.negativeInteger):
            self.destination.add((name, RDF.type, RDFS.Datatype))


class RDFS_Semantics(CompleteDatatypeAxioms, owlrl.RDFS_Semantics):
    pass


class OWLRL_Semantics(CompleteDatatypeAxioms, owlrl.OWLRL_Semantics):
    pass


class RDFS_OWLRL_Semantics(CompleteDatatypeAxioms, owlrl.RDFS_OWLRL_Semantics):
    pass
