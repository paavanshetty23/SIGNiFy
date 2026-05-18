"""
signs — Sign language definitions for ISL, BSL, and ASL.

On import, all language sign definitions are registered into the global
sign registry.
"""

from .sign_library import (
    ArmPose,
    BodyPose,
    SignDefinition,
    SignFrame,
    SignLookupResult,
    SignRegistry,
    get_registry,
    lookup_sign,
    register_sign,
    resolve_sign,
)
from . import isl_signs, bsl_signs, asl_signs

# Auto-register all sign languages into the global registry
_registry = get_registry()
isl_signs.register_all(_registry)
bsl_signs.register_all(_registry)
asl_signs.register_all(_registry)

__all__ = [
    "ArmPose",
    "BodyPose",
    "SignDefinition",
    "SignFrame",
    "SignLookupResult",
    "SignRegistry",
    "get_registry",
    "lookup_sign",
    "register_sign",
    "resolve_sign",
]
