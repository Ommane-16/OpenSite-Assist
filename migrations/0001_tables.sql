CREATE TABLE tenants (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name            text NOT NULL CHECK (btrim(name) <> ''),
    status          text NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active', 'paused', 'deleting')),
    daily_spend_cap numeric(10, 2) NOT NULL DEFAULT 2.00 CHECK (daily_spend_cap >= 0),
    created_at      timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE bots (
    id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id         uuid NOT NULL REFERENCES tenants (id),
    mode              text NOT NULL DEFAULT 'strict' CHECK (mode IN ('strict', 'hybrid')),
    -- Off until ADR-008 is accepted.
    general_knowledge boolean NOT NULL DEFAULT false,
    partial_behaviour text NOT NULL DEFAULT 'caveat'
                      CHECK (partial_behaviour IN ('caveat', 'refuse')),
    fallback_text     text NOT NULL DEFAULT 'Sorry, I could not find that information.',
    contact_text      text,
    thresholds        jsonb NOT NULL DEFAULT '{}' CHECK (jsonb_typeof(thresholds) = 'object'),
    theme             jsonb NOT NULL DEFAULT '{}' CHECK (jsonb_typeof(theme) = 'object'),
    config_version    integer NOT NULL DEFAULT 1 CHECK (config_version > 0),
    created_at        timestamptz NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, id)
);

CREATE TABLE api_keys (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id       uuid NOT NULL REFERENCES tenants (id),
    bot_id          uuid,
    type            text NOT NULL CHECK (type IN ('public', 'secret')),
    scope           text CHECK (scope IN ('chat', 'admin')),
    prefix          text NOT NULL UNIQUE,
    hash            bytea NOT NULL,
    allowed_origins text[] NOT NULL DEFAULT '{}',
    revoked_at      timestamptz,
    created_at      timestamptz NOT NULL DEFAULT now(),
    -- ADR-010: a key can only point at a bot of its own tenant.
    FOREIGN KEY (tenant_id, bot_id) REFERENCES bots (tenant_id, id),
    CHECK (type <> 'public' OR bot_id IS NOT NULL),
    CHECK ((type = 'secret') = (scope IS NOT NULL))
);

CREATE INDEX api_keys_tenant_bot_idx ON api_keys (tenant_id, bot_id);
