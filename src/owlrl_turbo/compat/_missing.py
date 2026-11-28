"""Typed refusal for owlrl names that owlrl-turbo does not provide (ADR 0014)."""

# bounded: the closed set of owlrl 7.6.2 top-level names without a native implementation.
UNPROVIDED = frozenset({"OWLRL_Extension", "OWLRL_Extension_Trimming", "convert_graph"})
"""owlrl 7.6.2 public names that the alias refuses explicitly instead of omitting silently."""


class TurboAliasAttributeError(AttributeError):
    """An owlrl attribute that the owlrl-turbo compatibility package does not provide."""


def missing_attribute(module: str, name: str) -> AttributeError:
    """The error for ``getattr(owlrl, name)``: typed for owlrl names, plain otherwise."""
    if name in UNPROVIDED:
        return TurboAliasAttributeError(
            f"owlrl.{name} is not provided by owlrl-turbo, which aliases 'owlrl' to "
            f"'owlrl_turbo.compat'. Set OWLRL_TURBO_ALIAS=0 (or TURBO_ALIAS=0) to import "
            "the real owlrl distribution instead."
        )
    return AttributeError(f"module {module!r} has no attribute {name!r}")
