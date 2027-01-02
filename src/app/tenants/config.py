"""Bot configuration. Every function takes a tenant-scoped connection."""

import json
import unicodedata
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, model_validator

from app.db import TenantConnection


def _storable(value: str) -> str:
    # Postgres cannot hold NUL, and lone surrogates are not valid UTF-8.
    if "\x00" in value or any("\ud800" <= char <= "\udfff" for char in value):
        raise ValueError("contains characters that cannot be stored")
    return value


def _plain_text(value: object) -> object:
    """Trim, unify line breaks and refuse control characters. Markup stays literal text."""
    if not isinstance(value, str):
        return value  # the str type check rejects it
    text = value.replace("\r\n", "\n").strip()
    if any(c != "\n" and unicodedata.category(c) in ("Cc", "Cs") for c in text):
        raise ValueError("contains control characters")
    return text


def _one_line(value: str) -> str:
    if "\n" in value:
        raise ValueError("must be a single line")
    return value


class Theme(BaseModel):
    """Widget appearance. Visitors see it: the widget must render text as text."""

    model_config = ConfigDict(extra="forbid", strict=True)

    # Exactly six hex digits, so nothing else can reach a stylesheet.
    primary_color: (
        Annotated[str, Field(pattern=r"^#[0-9A-Fa-f]{6}$"), AfterValidator(str.lower)] | None
    ) = None
    position: Literal["bottom-right", "bottom-left"] | None = None
    title: (
        Annotated[
            str,
            BeforeValidator(_plain_text),
            Field(min_length=1, max_length=60),
            AfterValidator(_one_line),
        ]
        | None
    ) = None
    greeting: Annotated[str, BeforeValidator(_plain_text), Field(max_length=300)] | None = None

    @model_validator(mode="after")
    def omit_rather_than_null(self) -> "Theme":
        if any(getattr(self, name) is None for name in self.model_fields_set):
            raise ValueError("leave a property out instead of sending null")
        return self


Mode = Literal["strict", "hybrid"]
Partial = Literal["caveat", "refuse"]


class BotConfig(BaseModel):
    bot_id: UUID
    mode: Mode
    general_knowledge: bool
    partial_behaviour: Partial
    fallback_text: str
    contact_text: str | None
    theme: dict[str, Any]
    config_version: int


class ConfigPatch(BaseModel):
    """The editable fields. Anything else, including tenant_id, is rejected."""

    model_config = ConfigDict(extra="forbid", strict=True)

    mode: Mode | None = None
    partial_behaviour: Partial | None = None
    fallback_text: (
        Annotated[str, Field(min_length=1, max_length=1000), AfterValidator(_storable)] | None
    ) = None
    contact_text: Annotated[str, Field(max_length=500), AfterValidator(_storable)] | None = None

    theme: Theme | None = None  # replaces the whole object; {} means widget defaults

    @model_validator(mode="after")
    def only_contact_text_may_be_null(self) -> "ConfigPatch":
        for name in self.model_fields_set - {"contact_text"}:
            if getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null")
        return self


def bot_ids(conn: TenantConnection) -> list[UUID]:
    """Up to two, enough to tell whether the choice is ambiguous."""
    return [row[0] for row in conn.execute("SELECT id FROM bots LIMIT 2").fetchall()]


def load(conn: TenantConnection, bot_id: UUID, *, lock: bool = False) -> BotConfig | None:
    query = (
        "SELECT id, mode, general_knowledge, partial_behaviour, fallback_text, contact_text, "
        "theme, config_version FROM bots WHERE id = %s"
    )
    row = conn.execute(query + " FOR UPDATE" if lock else query, [bot_id]).fetchone()
    if row is None:
        return None
    return BotConfig.model_validate(dict(zip(BotConfig.model_fields, row, strict=True)))


def apply(conn: TenantConnection, current: BotConfig, patch: ConfigPatch) -> list[str]:
    """Write the changes to a locked row; return the names of fields that differ."""
    values = patch.model_dump(exclude_unset=True)
    changed = sorted(name for name, value in values.items() if getattr(current, name) != value)
    if changed:
        new = current.model_copy(update=values)
        conn.execute(
            "UPDATE bots SET mode = %s, partial_behaviour = %s, fallback_text = %s, "
            "contact_text = %s, theme = %s::jsonb, config_version = config_version + 1 "
            "WHERE id = %s",
            [
                new.mode,
                new.partial_behaviour,
                new.fallback_text,
                new.contact_text,
                json.dumps(new.theme),
                new.bot_id,
            ],
        )
    return changed
