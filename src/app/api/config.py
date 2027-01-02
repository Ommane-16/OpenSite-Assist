"""GET and PATCH /v1/config."""

import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request

from app.api.auth import get_database, require_admin_key
from app.api.errors import ApiError
from app.auth.keys import KeyIdentity
from app.db import Database, TenantConnection
from app.tenants import config
from app.tenants.config import BotConfig, ConfigPatch

router = APIRouter()
logger = logging.getLogger("app.config_api")

Key = Annotated[KeyIdentity, Depends(require_admin_key)]
Db = Annotated[Database, Depends(get_database)]


def _not_allowed() -> ApiError:
    # One answer for another tenant's bot, a missing bot and a bot outside the key.
    return ApiError(403, "bot_not_allowed", "This key cannot use that bot.")


def _select(conn: TenantConnection, identity: KeyIdentity, requested: UUID | None) -> UUID:
    if identity.bot_id:
        if requested not in (None, identity.bot_id):
            raise _not_allowed()
        return identity.bot_id
    if requested:
        return requested
    found = config.bot_ids(conn)
    if len(found) > 1:
        raise ApiError(400, "invalid_request", "bot_id is required.")
    if not found:
        raise _not_allowed()
    return found[0]


@router.get("/v1/config")
def read_config(
    request: Request, identity: Key, database: Db, bot_id: UUID | None = None
) -> BotConfig:
    with database.tenant(identity.tenant_id) as conn:
        found = config.load(conn, _select(conn, identity, bot_id))
        if found is None:
            raise _not_allowed()
    request.state.bot_id = found.bot_id
    return found


@router.patch("/v1/config")
def update_config(
    request: Request,
    patch: ConfigPatch,
    identity: Key,
    database: Db,
    bot_id: UUID | None = None,
) -> BotConfig:
    with database.tenant(identity.tenant_id) as conn:
        current = config.load(conn, _select(conn, identity, bot_id), lock=True)
        if current is None:
            raise _not_allowed()
        changed = config.apply(conn, current, patch)
        saved = config.load(conn, current.bot_id)
        assert saved  # noqa: S101 - locked above
    request.state.bot_id = saved.bot_id
    if changed:  # logged after the commit, by field name only
        logger.info("config_changed", extra={"bot_id": saved.bot_id, "changed": changed})
    return saved
