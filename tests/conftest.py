"""Make the shared owlrl reference helpers importable under --import-mode=importlib.

Differential tests compare owlrl-turbo with the real owlrl and with ordinary
rdflib graphs, so the import aliases stay off for the test process and every
subprocess it starts (ADR 0014). The alias tests turn them on explicitly.

A new installation has the aliases on. ``TEST_WITH_ALIASES=1`` runs the tests that
way, without those that need an original package.
"""

import os
import sys
from pathlib import Path

import pytest

WITH_ALIASES = os.environ.get("TEST_WITH_ALIASES") == "1"
for _switch in ("RDFLIB_TURBO_ALIAS", "OWLRL_TURBO_ALIAS", "PYSHACL_TURBO_ALIAS"):
    if WITH_ALIASES:
        os.environ.pop(_switch, None)
    else:
        os.environ[_switch] = "0"

TESTS = str(Path(__file__).resolve().parent)
if TESTS not in sys.path:
    sys.path.insert(0, TESTS)


def pytest_collection_modifyitems(items):
    """Leave out the tests that need an original package if the aliases take its place."""
    for item in items:
        for marker in item.iter_markers("needs_original"):
            reason = marker.kwargs.get("reason")
            if marker.args or set(marker.kwargs) != {"reason"} or not str(reason).strip():
                raise pytest.UsageError(f'{item.nodeid}: needs_original needs reason="..."')
            if WITH_ALIASES:
                item.add_marker(pytest.mark.skip(reason=f"needs an original: {reason}"))
