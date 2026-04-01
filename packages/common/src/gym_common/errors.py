"""Shared domain errors for the Gym Growth System."""

from __future__ import annotations


class DomainError(Exception):
    """Base domain error with an HTTP-compatible status code."""

    status_code = 400
    error_code = "domain_error"

    def __init__(self, message: str) -> None:
        """Store the human-readable error message."""

        super().__init__(message)
        self.message = message


class UnauthorizedError(DomainError):
    """Raised when authentication or authorization fails."""

    status_code = 401
    error_code = "unauthorized"


class PolicyViolationError(DomainError):
    """Raised when a server-side policy rule blocks an action."""

    status_code = 422
    error_code = "policy_violation"


class NotFoundError(DomainError):
    """Raised when a requested object is missing."""

    status_code = 404
    error_code = "not_found"


class ConflictError(DomainError):
    """Raised when a write conflicts with current state."""

    status_code = 409
    error_code = "conflict"

