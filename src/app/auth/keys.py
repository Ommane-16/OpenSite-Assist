"""Secret API keys: generation, hashing and lookup.

A key is `sk_<12 hex>_<43 url-safe characters>`. The first two parts are a public
identifier. The last holds 256 random bits, so a plain SHA-256 is enough: there is
nothing to guess, and a slow password hash would only slow every request.
"""

import hashlib
import re
import secrets
from dataclasses import dataclass, field
from uuid import UUID

from app.db import Database

KEY_PATTERN = re.compile(r"(sk_[0-9a-f]{12})_[A-Za-z0-9_-]{43}")


@dataclass(frozen=True)
class NewKey:
    key: str = field(repr=False)  # shown once, never stored
    prefix: str
    digest: bytes = field(repr=False)


@dataclass(frozen=True)
class KeyIdentity:
    """Who a valid key belongs to. The only source of a request's tenant."""

    tenant_id: UUID
    bot_id: UUID | None
    scope: str
    tenant_status: str  # the caller must refuse 'paused'


def hash_key(key: str) -> bytes:
    return hashlib.sha256(key.encode()).digest()


def generate_key() -> NewKey:
    prefix = f"sk_{secrets.token_hex(6)}"
    key = f"{prefix}_{secrets.token_urlsafe(32)}"
    return NewKey(key, prefix, hash_key(key))


def authenticate(database: Database, presented: str) -> KeyIdentity | None:
    """Return the key's identity, or None if it is malformed, unknown or revoked."""
    match = KEY_PATTERN.fullmatch(presented)
    if match is None:
        return None
    row = database.lookup_api_key(match[1], hash_key(presented))
    return KeyIdentity(*row) if row else None
