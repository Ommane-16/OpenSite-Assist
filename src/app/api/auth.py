"""Turns the Authorization header into a tenant. Nothing else may supply one."""

from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.errors import ApiError
from app.auth.keys import KeyIdentity, authenticate
from app.db import Database, DatabaseError

bearer = HTTPBearer(auto_error=False)


def get_database(request: Request) -> Database:
    database: Database | None = getattr(request.app.state, "database", None)
    if database is None:
        raise DatabaseError("No database is configured")
    return database


def require_admin_key(
    request: Request,
    database: Annotated[Database, Depends(get_database)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> KeyIdentity:
    identity = authenticate(database, credentials.credentials) if credentials else None
    if identity is None:
        raise ApiError(401, "unauthorized", "A valid API key is required.")
    request.state.tenant_id = identity.tenant_id
    if identity.tenant_status != "active":
        raise ApiError(403, "tenant_paused", "This account is paused.")
    if identity.scope != "admin":
        raise ApiError(403, "insufficient_scope", "This key cannot use this endpoint.")
    return identity
