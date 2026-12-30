ALTER TABLE tenants ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenants FORCE ROW LEVEL SECURITY;
ALTER TABLE bots ENABLE ROW LEVEL SECURITY;
ALTER TABLE bots FORCE ROW LEVEL SECURITY;
ALTER TABLE api_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE api_keys FORCE ROW LEVEL SECURITY;

-- app: its own tenant only. nullif: after a transaction the setting reads as ''.
CREATE POLICY app_read ON tenants FOR SELECT TO app
    USING (id = nullif(current_setting('app.tenant', true), '')::uuid);
CREATE POLICY app_tenant ON bots TO app
    USING (tenant_id = nullif(current_setting('app.tenant', true), '')::uuid)
    WITH CHECK (tenant_id = nullif(current_setting('app.tenant', true), '')::uuid);

GRANT SELECT ON tenants, bots TO app;
GRANT UPDATE (mode, general_knowledge, partial_behaviour, fallback_text, contact_text,
              thresholds, theme, config_version) ON bots TO app;

-- operator: manages every tenant, deletes nothing, cannot read key hashes.
CREATE POLICY operator_all ON tenants TO operator USING (true) WITH CHECK (true);
CREATE POLICY operator_all ON bots TO operator USING (true) WITH CHECK (true);
CREATE POLICY operator_all ON api_keys TO operator USING (true) WITH CHECK (true);

GRANT SELECT, INSERT ON tenants, bots TO operator;
GRANT UPDATE (status, daily_spend_cap) ON tenants TO operator;
GRANT INSERT ON api_keys TO operator;
GRANT SELECT (id, tenant_id, bot_id, type, scope, prefix, allowed_origins, revoked_at, created_at)
    ON api_keys TO operator;
GRANT UPDATE (revoked_at) ON api_keys TO operator;

-- key_lookup: will own the lookup function (step 4). Read-only, before a tenant is known.
CREATE POLICY key_lookup_read ON tenants FOR SELECT TO key_lookup USING (true);
CREATE POLICY key_lookup_read ON api_keys FOR SELECT TO key_lookup USING (true);

GRANT SELECT (id, status) ON tenants TO key_lookup;
GRANT SELECT (tenant_id, bot_id, type, scope, prefix, hash, allowed_origins, revoked_at)
    ON api_keys TO key_lookup;
