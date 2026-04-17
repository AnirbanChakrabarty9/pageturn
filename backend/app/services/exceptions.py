"""Domain-specific exceptions.

These are raised by the service layer and translated into gRPC status
codes by the server. Keeping them separate from gRPC means the service
logic stays transport-agnostic.
"""


class NotFoundError(Exception):
    """Raised when a requested resource does not exist."""
    pass


class AlreadyExistsError(Exception):
    """Raised when a resource conflicts with an existing one (e.g. duplicate ISBN)."""
    pass


class PreconditionFailedError(Exception):
    """Raised when an operation can't proceed due to business rules
    (e.g. no copies available, member inactive)."""
    pass


class ValidationError(Exception):
    """Raised when input fails validation."""
    pass
