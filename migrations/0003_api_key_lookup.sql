-- The one query that runs before a tenant is known. It takes the hash and never returns it.
CREATE FUNCTION public.lookup_api_key(p_prefix text, p_hash bytea)
    RETURNS TABLE (tenant_id uuid, bot_id uuid, scope text, tenant_status text)
    LANGUAGE sql STABLE SECURITY DEFINER
    SET search_path = pg_catalog, pg_temp
AS $$
    SELECT k.tenant_id, k.bot_id, k.scope, t.status
    FROM public.api_keys k
    JOIN public.tenants t ON t.id = k.tenant_id
    WHERE k.prefix = p_prefix
      AND k.hash = p_hash
      AND k.type = 'secret'
      AND k.revoked_at IS NULL
      AND t.status <> 'deleting'
$$;

REVOKE ALL ON FUNCTION public.lookup_api_key(text, bytea) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.lookup_api_key(text, bytea) TO app;

-- Handing over ownership needs CREATE on the schema, only for this statement.
GRANT CREATE ON SCHEMA public TO key_lookup;
ALTER FUNCTION public.lookup_api_key(text, bytea) OWNER TO key_lookup;
REVOKE CREATE ON SCHEMA public FROM key_lookup;

-- Revocation is permanent, whoever runs the update.
CREATE FUNCTION public.keep_revocation() RETURNS trigger
    LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp
AS $$
BEGIN
    IF OLD.revoked_at IS NOT NULL AND NEW.revoked_at IS DISTINCT FROM OLD.revoked_at THEN
        RAISE EXCEPTION 'a revoked key cannot be changed back' USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END
$$;

CREATE TRIGGER api_keys_keep_revocation BEFORE UPDATE ON public.api_keys
    FOR EACH ROW EXECUTE FUNCTION public.keep_revocation();
