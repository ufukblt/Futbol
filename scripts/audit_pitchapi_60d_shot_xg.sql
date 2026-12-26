-- Read-only 60-day PitchAPI shot-xG integrity audit.
-- Window is calculated from the Istanbul local date (Europe/Istanbul).
-- Match-level-only rows observed recently but belonging to older fixtures are excluded.
WITH bounds AS (
  SELECT
    ((now() AT TIME ZONE 'Europe/Istanbul')::date - INTERVAL '60 days')::date AS first_match_date,
    (now() AT TIME ZONE 'Europe/Istanbul')::date AS last_match_date
),
latest AS (
  SELECT DISTINCT ON (m.provider_match_id)
    m.provider_match_id, m.league, m.home_team_id, m.away_team_id,
    m.home_xg, m.away_xg, m.shots_total, m.shot_payload_sha256,
    m.match_payload_sha256, m.match_date, m.observed_at_utc, m.ingestion_run_id
  FROM public.pitchapi_match_xg_snapshots m
  CROSS JOIN bounds b
  WHERE m.match_date BETWEEN b.first_match_date AND b.last_match_date
  ORDER BY m.provider_match_id, m.observed_at_utc DESC, m.id DESC
),
shots AS (
  SELECT DISTINCT ON (s.provider_match_id, s.shot_payload_sha256, s.shot_key)
    s.provider_match_id, s.shot_payload_sha256, s.shot_key,
    s.team_id, s.expected_goals, s.period
  FROM public.pitchapi_shot_xg_snapshots s
  JOIN latest m
    ON m.provider_match_id = s.provider_match_id
   AND m.shot_payload_sha256 = s.shot_payload_sha256
  ORDER BY s.provider_match_id, s.shot_payload_sha256, s.shot_key,
           s.observed_at_utc DESC, s.id DESC
),
per_match AS (
  SELECT
    m.provider_match_id, m.league, m.home_team_id, m.away_team_id,
    m.home_xg, m.away_xg, m.shots_total,
    m.shot_payload_sha256, m.match_payload_sha256, m.ingestion_run_id,
    COUNT(s.shot_key) AS unique_shot_count,
    COUNT(*) FILTER (WHERE s.period IS NULL OR BTRIM(s.period) = '') AS null_periods,
    COUNT(*) FILTER (WHERE s.expected_goals IS NULL) AS null_xg,
    COUNT(*) FILTER (WHERE s.expected_goals < 0) AS negative_xg,
    COALESCE(SUM(s.expected_goals) FILTER (WHERE s.team_id = m.home_team_id), 0) AS home_shot_xg,
    COALESCE(SUM(s.expected_goals) FILTER (WHERE s.team_id = m.away_team_id), 0) AS away_shot_xg
  FROM latest m
  LEFT JOIN shots s
    ON s.provider_match_id = m.provider_match_id
   AND s.shot_payload_sha256 = m.shot_payload_sha256
  GROUP BY
    m.provider_match_id, m.league, m.home_team_id, m.away_team_id,
    m.home_xg, m.away_xg, m.shots_total, m.shot_payload_sha256,
    m.match_payload_sha256, m.ingestion_run_id
)
SELECT
  league,
  COUNT(*) AS match_count,
  COUNT(*) FILTER (
    WHERE shot_payload_sha256 ~ '^[0-9a-f]{64}$'
      AND match_payload_sha256 ~ '^[0-9a-f]{64}$'
  ) AS valid_hash_pairs,
  COUNT(*) FILTER (WHERE unique_shot_count = shots_total) AS shot_count_parity,
  COUNT(*) FILTER (
    WHERE null_periods = 0 AND null_xg = 0 AND negative_xg = 0
  ) AS valid_shot_fields,
  COUNT(*) FILTER (
    WHERE ABS(home_shot_xg - home_xg) < 0.000001
      AND ABS(away_shot_xg - away_xg) < 0.000001
  ) AS match_xg_sum_parity,
  SUM(unique_shot_count) AS unique_shot_rows,
  SUM(null_periods) AS null_period_rows,
  SUM(null_xg) AS null_xg_rows,
  SUM(negative_xg) AS negative_xg_rows,
  ARRAY_AGG(DISTINCT ingestion_run_id) AS ingestion_run_ids
FROM per_match
GROUP BY league
ORDER BY league;

-- Separate diagnostic for source rows rejected by recent PitchAPI ingestion.
SELECT
  id AS ingestion_run_id,
  started_at,
  completed_at,
  status,
  rejected_rows,
  metadata->'source_window' AS source_window,
  metadata->'rejection_reasons' AS rejection_reasons,
  metadata->'rejection_diagnostics' AS rejection_diagnostics
FROM public.pitchapi_ingestion_runs
WHERE source = 'pitchapi'
  AND started_at >= now() - INTERVAL '30 days'
ORDER BY id DESC;
