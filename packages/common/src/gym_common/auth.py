"""Auth helpers for HTTP services and middleware."""

from __future__ import annotations

from collections.abc import Iterable

from gym_schemas import UserRole

from gym_common.errors import UnauthorizedError


def extract_bearer_token(authorization_header: str | None) -> str | None:
    """Extract a bearer token from an Authorization header."""

    if authorization_header is None:
        return None
    prefix = "Bearer "
    if not authorization_header.startswith(prefix):
        return None
    return authorization_header[len(prefix) :].strip()


def require_bearer_token(authorization_header: str | None, expected_token: str) -> None:
    """Validate a bearer token against the configured secret."""

    token = extract_bearer_token(authorization_header)
    if token != expected_token:
        raise UnauthorizedError("Invalid bearer token.")


def parse_role(role_header: str | None) -> UserRole:
    """Parse the placeholder admin role header."""

    if role_header is None:
        raise UnauthorizedError("Missing X-Role header.")
    try:
        return UserRole(role_header)
    except ValueError as error:
        raise UnauthorizedError(f"Unsupported role: {role_header}") from error


def require_role(role: UserRole, allowed_roles: Iterable[UserRole]) -> None:
    """Ensure the current role is allowed for an action."""

    if role not in set(allowed_roles):
        raise UnauthorizedError("Role is not allowed for this action.")

