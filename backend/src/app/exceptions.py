# backend/src/app/exceptions.py
class DomainException(Exception):
    """Base class for all business-rule violations."""


class NotFoundException(DomainException):
    def __init__(self, resource: str, identifier):
        self.resource = resource
        self.identifier = identifier
        super().__init__(f"{resource} {identifier!r} not found.")


class ConflictException(DomainException):
    """Unique-constraint / duplicate-resource violations."""
    def __init__(self, resource: str, identifier):
        self.resource = resource
        self.identifier = identifier
        super().__init__(f"{resource} {identifier!r} already exists.")


class ValidationException(DomainException):
    """Business-rule violations (e.g. address belongs to wrong customer)."""
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)
