# Supabase private xG store

This directory contains the versioned database schema for the football model's PitchAPI xG data store.

## Tables

- `pitchapi_ingestion_runs`: auditable ingestion attempts and aggregate row counts.
- `pitchapi_match_xg`: complete, normalized match-level home/away xG and source hashes.
- `pitchapi_team_venue_strength`: league-only last-five venue-specific xG/xGA aggregates.

All three tables have Row Level Security enabled. No access is granted to `anon` or `authenticated`; the ingestion process uses the Supabase `service_role` key only. Never put that key in source code, a commit, an issue, or a public workflow log.

## Apply the migration

The migration is `migrations/20261213160000_pitchapi_private_xg_store.sql`.

If the Supabase GitHub integration is configured to deploy migrations from this repository and branch, verify the migration appears as applied in the Supabase dashboard. If not, apply the SQL migration once through the Supabase SQL Editor. Do not apply it repeatedly by hand if it is already recorded as applied.

## Upload normalized data

The uploader is `supabase_upload_pitchapi_xg.py`. It accepts only the two versioned normalized schemas and sends only complete match xG rows and league-only team strength rows. It does not upload raw provider payloads.

Required private environment variables:

- `SUPABASE_URL`: project URL, HTTPS.
- `SUPABASE_SERVICE_ROLE_KEY`: service-role secret. Keep it in a private local environment or GitHub Actions repository secret; never expose it in a public log.

Example:

```bash
python supabase_upload_pitchapi_xg.py --matches /private/match_team_xg.json --team-strength /private/model_inputs.json
```

A successful response reports the ingestion run ID and aggregate row counts only. The uploader upserts by stable provider/match and team/venue/source-snapshot keys. It does not alter frozen predictions.

## Security boundary

The GitHub repository is public. Only schema, code, and non-sensitive documentation belong here. Never commit raw PitchAPI responses, normalized per-match xG values, team-level xG/xGA, Supabase URLs containing credentials, or any Supabase key. Do not create public Actions artifacts containing these datasets.
