"""The start-up alias serves ``import owlrl`` and can be turned off (ADR 0014)."""

import importlib
import os
import runpy
import subprocess
import sys
from pathlib import Path

import pytest
from owlrl_reference import CorpusReport, Fixture, Ledger

import owlrl_turbo
import owlrl_turbo_alias as hook
from owlrl_turbo import compat
from owlrl_turbo.compat import _missing
from owlrl_turbo_alias import OWLRL, AliasFinder, AliasLoader, TurboAlias, TurboAliasError

ROOT = Path(__file__).resolve().parents[1]
PTH = (ROOT / "src/owlrl_turbo_alias.pth").read_text()
SWITCHES = {"OWLRL_TURBO_ALIAS", "RDFLIB_TURBO_ALIAS", "TURBO_ALIAS"}


def alias_env(**values):
    env = {k: v for k, v in os.environ.items() if k not in SWITCHES}
    env.update(values)
    return env


def python(code, env):
    # The editable test install has no site-packages .pth; run its exact line first.
    completed = subprocess.run(
        [sys.executable, "-c", PTH + code],
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
        check=False,
    )
    return completed.returncode, completed.stdout.strip(), completed.stderr


def test_the_pth_line_installs_the_alias():
    assert PTH == "import owlrl_turbo_alias; owlrl_turbo_alias.install()\n"


def test_the_hook_module_defines_its_alias_without_engine_imports():
    namespace = runpy.run_path(hook.__file__, run_name="owlrl_turbo_alias_fresh")
    assert namespace["OWLRL"].switch == "OWLRL_TURBO_ALIAS"
    assert namespace["SHARED_SWITCH"] == "TURBO_ALIAS"
    assert namespace["TYPE_CHECKING"] is False


def test_the_alias_targets_the_compatibility_package():
    assert OWLRL.target_name("owlrl") == "owlrl_turbo.compat"
    assert OWLRL.target_name("owlrl.OWLRL") == "owlrl_turbo.compat.OWLRL"
    assert OWLRL.target_name("owlrl_turbo") is None
    assert OWLRL.target_name("owlrlx") is None


@pytest.mark.parametrize(
    "environ",
    [
        {"OWLRL_TURBO_ALIAS": "0"},
        {"OWLRL_TURBO_ALIAS": " Off "},
        {"OWLRL_TURBO_ALIAS": "FALSE"},
        {"TURBO_ALIAS": "no"},
        {"OWLRL_TURBO_ALIAS": "1", "TURBO_ALIAS": "0"},
    ],
)
def test_either_switch_turns_the_alias_off(environ):
    assert not OWLRL.enabled(environ)
    assert AliasFinder(OWLRL, environ).find_spec("owlrl") is None


@pytest.mark.parametrize("environ", [{}, {"OWLRL_TURBO_ALIAS": "1"}, {"TURBO_ALIAS": "yes"}])
def test_the_alias_is_on_by_default(environ):
    assert OWLRL.enabled(environ)


def test_the_finder_binds_the_alias_to_the_compatibility_module():
    finder = AliasFinder(OWLRL, {})
    assert finder.find_spec("rdflib") is None
    package = finder.find_spec("owlrl")
    assert package.name == "owlrl" and package.submodule_search_locations is not None
    assert package.loader.create_module(package) is compat
    assert package.loader.exec_module(compat) is None
    for name in ("RDFSClosure", "OWLRL", "CombinedClosure"):
        spec = finder.find_spec(f"owlrl.{name}")
        assert spec.submodule_search_locations is None
        assert isinstance(spec.loader, AliasLoader)
        assert spec.loader.create_module(spec) is importlib.import_module(
            f"owlrl_turbo.compat.{name}"
        )


@pytest.mark.parametrize(
    "name",
    [
        "owlrl.OWLRLExtras",
        "owlrl.AxiomaticTriples",
        "owlrl.Closure",
        "owlrl.DatatypeHandling",
        "owlrl.Namespaces",
        "owlrl.RestrictedDatatype",
        "owlrl.XsdDatatypes",
        "owlrl.graph_abstraction",
    ],
)
def test_a_module_the_compatibility_package_lacks_is_a_typed_error(name):
    with pytest.raises(TurboAliasError) as error:
        AliasFinder(OWLRL, {}).find_spec(name)
    message = str(error.value)
    assert error.value.name == name and isinstance(error.value, ImportError)
    assert "owlrl-turbo" in message and "real owlrl distribution" in message
    assert "OWLRL_TURBO_ALIAS=0" in message and "TURBO_ALIAS=0" in message


@pytest.mark.parametrize("name", sorted(_missing.UNPROVIDED))
def test_an_unprovided_top_level_name_is_a_typed_error(name):
    with pytest.raises(_missing.TurboAliasAttributeError, match="OWLRL_TURBO_ALIAS=0"):
        getattr(compat, name)


def test_an_unknown_top_level_name_is_a_plain_attribute_error():
    with pytest.raises(AttributeError) as error:
        compat.no_such_name
    assert type(error.value) is AttributeError


def test_install_registers_one_finder_first():
    finders = [object()]
    finder = hook.install(finders)
    assert finders[0] is finder and finder.alias is OWLRL
    assert hook.install(finders) is finder and len(finders) == 2


def test_turbo_alias_reports_the_owning_distribution():
    alias = TurboAlias(name="x", target="x_turbo.compat", distribution="x-turbo", switch="X")
    assert alias.target_name("x.y") == "x_turbo.compat.y"
    assert "x-turbo" in str(TurboAliasError(alias, "x.y"))


def test_the_compatibility_package_marks_itself():
    assert compat.__turbo__ is True
    assert compat.__turbo_version__ == owlrl_turbo.__version__
    assert compat.__version__ == compat.OWLRL_API_VERSION == "7.6.2"


def test_the_mirrored_names_are_the_native_objects():
    for name in compat.__all__:
        if name != "__version__":
            assert getattr(compat, name) is getattr(owlrl_turbo, name)
    assert compat.RDFSClosure.RDFS_Semantics is owlrl_turbo.RDFS_Semantics
    assert compat.OWLRL.OWLRL_Semantics is owlrl_turbo.OWLRL_Semantics
    assert compat.CombinedClosure.RDFS_OWLRL_Semantics is owlrl_turbo.RDFS_OWLRL_Semantics


def test_import_owlrl_is_turbo_by_default_with_the_reference_installed():
    code = (
        "import sys, owlrl, owlrl_turbo; from owlrl.OWLRL import OWLRL_Semantics; "
        "print(owlrl.__turbo__, owlrl.__version__, "
        "owlrl.DeductiveClosure is owlrl_turbo.DeductiveClosure, "
        "OWLRL_Semantics is owlrl_turbo.OWLRL_Semantics, "
        "sys.modules['owlrl'] is sys.modules['owlrl_turbo.compat'])"
    )
    assert python(code, alias_env())[:2] == (0, "True 7.6.2 True True True")


@pytest.mark.parametrize("switch", ["OWLRL_TURBO_ALIAS", "TURBO_ALIAS"])
def test_turning_the_alias_off_imports_the_reference(switch):
    code = (
        "import owlrl, owlrl.OWLRLExtras; "
        "print(hasattr(owlrl, '__turbo__'), owlrl.__version__, owlrl.OWLRLExtras.__name__)"
    )
    status, out, _ = python(code, alias_env(**{switch: "0"}))
    assert (status, out) == (0, "False 7.6.2 owlrl.OWLRLExtras")


def test_the_startup_hook_loads_no_engine_code():
    code = "import sys; print('owlrl_turbo_alias' in sys.modules, 'rdflib' in sys.modules)"
    assert python(code, alias_env())[:2] == (0, "True False")


def test_an_unprovided_module_names_both_distributions_in_a_child():
    status, _, err = python("import owlrl.OWLRLExtras", alias_env())
    assert status == 1 and "TurboAliasError" in err and "OWLRL_TURBO_ALIAS=0" in err


def test_owlrl_through_the_alias_expands_like_the_reference():
    code = (
        "import owlrl\n"
        "from rdflib import RDF, URIRef\nfrom rdflib.graph import Graph\n"
        "g = Graph().parse(data='<urn:a> a <urn:C> . <urn:C> <http://www.w3.org/2000/01/"
        "rdf-schema#subClassOf> <urn:D> .', format='turtle')\n"
        "owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(g)\n"
        "print((None, None, None) in g, len(list(g.triples((None, None, None)))) > 2, "
        "(URIRef('urn:a'), RDF.type, URIRef('urn:D')) in g)"
    )
    assert python(code, alias_env())[:2] == (0, "True True True")


@pytest.mark.needs_original(reason="the comparison takes RDFLib's own graphs")
def test_the_golden_ledger_stays_exact_through_import_owlrl():
    # ADR 0014 keeps differential reference graphs ordinary while engine calls
    # pass through `import owlrl`; enabling a second alias changes the subject.
    code = (
        f"import sys; sys.path.insert(0, {str(ROOT / 'tests')!r})\n"
        "import owlrl, owlrl_reference as ref\n"
        "assert owlrl.__turbo__\n"
        "from rdflib import Graph\n"
        "from rdflib.graph import Graph as ReferenceGraph\n"
        "assert Graph is ReferenceGraph\n"
        "ref.owlrl_turbo = owlrl\n"
        "report = ref.CorpusReport.measure(ref.Fixture.corpus(), ref.Ledger.load())\n"
        "assert report.observations() == report.ledger.expected_observations()\n"
        "print(report.exact, len(report.differences))"
    )
    status, out, err = python(code, alias_env(RDFLIB_TURBO_ALIAS="0"))
    assert status == 0, err
    turbo = CorpusReport.measure(Fixture.corpus(), Ledger.load())
    assert out == f"{turbo.exact} {len(turbo.differences)}"


def test_an_installed_wheel_activates_the_alias_at_start_up():
    if Path(hook.__file__).parent == ROOT / "src":
        pytest.skip("source checkout: the wheel acceptance run installs the .pth")
    code = "import sys, owlrl; print('owlrl_turbo_alias' in sys.modules, owlrl.__turbo__)"
    for env, expected in ((alias_env(), "True True"), (alias_env(TURBO_ALIAS="0"), None)):
        completed = subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True, env=env, check=False
        )
        if expected is None:
            assert "has no attribute '__turbo__'" in completed.stderr
        else:
            assert completed.stdout.strip() == expected, completed.stderr
