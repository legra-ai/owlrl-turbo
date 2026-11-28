"""Make the shared owlrl reference helpers importable under --import-mode=importlib.

Differential tests compare owlrl-turbo with the real owlrl and with ordinary
rdflib graphs, so the import aliases stay off for the test process and every
subprocess it starts (ADR 0014). The alias tests turn them on explicitly.
"""

import os
import sys
from pathlib import Path

os.environ["OWLRL_TURBO_ALIAS"] = "0"
os.environ["RDFLIB_TURBO_ALIAS"] = "0"

TESTS = str(Path(__file__).resolve().parent)
if TESTS not in sys.path:
    sys.path.insert(0, TESTS)
