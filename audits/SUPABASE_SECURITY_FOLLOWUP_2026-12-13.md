# Supabase security follow-up — 2026-12-13

## Finding

The Supabase schema inventory for project `lkxrcrwvcloqdlwyvbdv` reports Row Level Security disabled on:

- `public.pitchapi_match_xg_quarantine`
- 26 rows were present at the time of inspection.

A disabled-RLS table in the exposed `public` schema can be readable or writable by API roles when grants permit. Treat this as a data-exposure risk until access is verified and restricted.

The separate Supabase security issue query returned no critical issue records, but the schema inventory explicitly emitted this RLS-disabled advisory. The advisory is not dismissed by the empty issue list.

## Proposed remediation (not applied)

```sql
ALTER TABLE public.pitchapi_match_xg_quarantine ENABLE ROW LEVEL SECURITY;
```

This statement was deliberately **not** run automatically. Enabling RLS without policies blocks normal `anon` and `authenticated` access; before applying it, confirm whether any client-facing access is intended and define only the minimum required policies. Server-side service-role ingestion normally bypasses RLS, but validate the actual function's access path after the change.

## Handling rule

Do not expose quarantined provider rows publicly. Keep raw/quarantined provider data server-side. Re-check RLS and grants after remediation, and confirm that the PitchAPI ingestion workflow still succeeds.
