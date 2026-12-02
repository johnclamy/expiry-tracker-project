# backend/src/app/exceptions.py
class DomainError(Exception):
    """Base class for all business-rule violations."""


class NotFoundError(DomainError):
    def __init__(self, resource: str, identifier):
        self.resource = resource
        self.identifier = identifier
        super().__init__(f"{resource} {identifier!r} not found.")


class ConflictError(DomainError):
    """Unique-constraint / duplicate-resource violations."""


class ValidationError(DomainError):
    """Business-rule violations (e.g. address belongs to wrong customer)."""