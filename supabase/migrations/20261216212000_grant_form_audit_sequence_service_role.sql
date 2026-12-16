-- The append-only Form audit Edge Function uses service_role to insert
-- rows into football_forecast_audits. The table INSERT privilege alone is
-- insufficient because audit_id uses this sequence's nextval() default.
-- Keep sequence access private to service_role; anon/authenticated remain denied.
REVOKE ALL ON SEQUENCE public.football_forecast_audits_audit_id_seq FROM PUBLIC, anon, authenticated;
GRANT USAGE, SELECT ON SEQUENCE public.football_forecast_audits_audit_id_seq TO service_role;
