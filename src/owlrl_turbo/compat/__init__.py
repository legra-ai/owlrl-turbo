"""The ``owlrl`` import name, served by owlrl-turbo (ADR 0014).

``import owlrl`` resolves here through the start-up alias unless
``OWLRL_TURBO_ALIAS=0`` or ``TURBO_ALIAS=0`` is set. ``owlrl.__turbo__`` is
``True`` only on this package, so a program can always tell which engine it got.
"""

from importlib.metadata import version

from owlrl_turbo import (
    AUTO,
    JSON,
    RDFA,
    RDFXML,
    TURTLE,
    DeductiveClosure,
    OWLRL_Semantics,
    RDFS_OWLRL_Semantics,
    RDFS_Semantics,
    interpret_owl_imports,
    return_closure_class,
)
from owlrl_turbo.compat._missing import missing_attribute

OWLRL_API_VERSION = "7.6.2"
"""The pinned owlrl release whose public surface this package mirrors."""

__version__ = OWLRL_API_VERSION
"""Version checks written against owlrl compare with the mirrored API version."""

__turbo__ = True
"""Marker that ``owlrl`` is served by owlrl-turbo; the real owlrl has no such attribute."""

__turbo_version__ = version("owlrl-turbo")
"""The installed owlrl-turbo version."""

__all__ = [
    "AUTO",
    "JSON",
    "RDFA",
    "RDFXML",
    "TURTLE",
    "DeductiveClosure",
    "OWLRL_Semantics",
    "RDFS_OWLRL_Semantics",
    "RDFS_Semantics",
    "__version__",
    "interpret_owl_imports",
    "return_closure_class",
]


def __getattr__(name: str) -> object:
    raise missing_attribute(__name__, name)
