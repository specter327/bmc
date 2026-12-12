"""Canonical base class for BMC capability modules."""


class ModuleContract:
    """Base class identifying a class as a BMC capability module.

    CapabilitySource recognizes subclasses of this exact class object.
    Concrete modules declare their metadata in the CAPABILITY class attribute.
    """
