-- Security hardening: rejected PitchAPI rows remain private.
-- The GitHub OIDC ingestion Edge Function uses service_role, which bypasses RLS.
-- No client policies are created; anon/authenticated retain no direct table privileges.
alter table public.pitchapi_match_xg_quarantine enable row level security;
revoke all on public.pitchapi_match_xg_quarantine from anon, authenticated;
grant all on public.pitchapi_match_xg_quarantine to service_role;
