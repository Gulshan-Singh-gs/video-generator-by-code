"""Motion Graphics subsystem for OPVE.

Additive, opt-in package. Importing this package MUST have no side effects:
no network calls, no file writes, no provider initialization, and no changes
to global state or to the existing OPVE pipeline.
"""

__all__ = ["config", "schemas", "registry", "validator", "renderer", "compositor"]
__version__ = "1.0.0"
