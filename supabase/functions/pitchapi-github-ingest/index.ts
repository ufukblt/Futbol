import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createRemoteJWKSet, jwtVerify } from "npm:jose@5.9.6";

const JWKS = createRemoteJWKSet(new URL("https://token.actions.githubusercontent.com/.well-known/jwks"));
const EXPECTED_AUD = "supabase-pitchapi-ingest";
const EXPECTED_REPO = "ufukblt/Futbol";
const EXPECTED_REF = "refs/heads/main";
const EXPECTED_WORKFLOWS = new Set([
  "ufukblt/Futbol/.github/workflows/pitchapi-live-verification.yml@refs/heads/main",
  "ufukblt/Futbol/.github/workflows/pitchapi-lineup-snapshots.yml@refs/heads/main"
]);
const ALLOWED_COMPETITIONS = new Map([
  ["l_4WFCIZ", "Premier League"],
  ["l_0ErfuF", "La Liga"],
  ["l_1Isor4", "Bundesliga"],
  ["l_0ALvwF", "Serie A"],
  ["l_3FJFUl", "Ligue 1"],
]);

function response(status: number, body: Record<string, unknown>) {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });
}
function isSha(v: unknown): v is string { return typeof v === "string" && /^[0-9a-f]{64}$/.test(v); }
function finiteNonNegative(v: unknown): v is number { return typeof v === "number" && Number.isFinite(v) && v >= 0; }
function iso(v: unknown): string | null {
  if (typeof v !== "string") return null;
  const d = new Date(v);
  return Number.isNaN(d.getTime()) ? null : d.toISOString();
}
function kickoff(date: unknown, time: unknown): string | null {
  if (typeof date !== "string") return null;
  if (typeof time === "string" && time.length > 0) {
    const direct = iso(time);
    if (direct) return direct;
    const combined = iso(date + "T" + time + (/[zZ]|[+-]\d\d:\d\d$/.test(time) ? "" : "Z"));
    if (combined) return combined;
  }
  return iso(date);
}


async function ingestShotBatch(body: Record<string, unknown>, url: string, headers: Record<string, string>) {
  const runId = Number(body.ingestion_run_id);
  const shots = body.shots;
  if (!Number.isInteger(runId) || runId <= 0 || !Array.isArray(shots) || shots.length < 1 || shots.length > 1000) {
    return response(400, { error: "INVALID_SHOT_BATCH" });
  }
  const runRes = await fetch(url + "/rest/v1/pitchapi_ingestion_runs?id=eq." + runId + "&select=id,status", { headers });
  if (!runRes.ok) return response(502, { error: "INGESTION_RUN_LOOKUP_FAILED" });
  const runs = await runRes.json();
  if (!Array.isArray(runs) || runs.length !== 1 || runs[0].status !== "completed") {
    return response(409, { error: "INGESTION_RUN_NOT_COMPLETED" });
  }
  const matchIds = [...new Set(shots.map((s: Record<string, unknown>) => String(s.match_id || "")))].filter(Boolean);
  if (matchIds.length < 1 || matchIds.length > 500) return response(400, { error: "INVALID_SHOT_MATCH_SET" });
  const query = new URLSearchParams({
    select: "provider_match_id,home_team_id,away_team_id",
    ingestion_run_id: "eq." + runId,
    provider_match_id: "in.(" + matchIds.join(",") + ")"
  });
  const matchRes = await fetch(url + "/rest/v1/pitchapi_match_xg_snapshots?" + query.toString(), { headers });
  if (!matchRes.ok) return response(502, { error: "SHOT_PARENT_MATCH_LOOKUP_FAILED" });
  const parentRows = await matchRes.json();
  const parentById = new Map((parentRows as Array<Record<string, unknown>>).map((m) => [String(m.provider_match_id), m]));
  const rows = [];
  for (const s of shots as Array<Record<string, unknown>>) {
    const matchId = String(s.match_id || "");
    const parent = parentById.get(matchId);
    const teamId = String(s.team_id || "");
    const observed = iso(s.observed_at_utc);
    if (!parent || !teamId || (teamId !== String(parent.home_team_id) && teamId !== String(parent.away_team_id)) ||
        typeof s.shot_key !== "string" || !s.shot_key || !Number.isInteger(s.period_index) || (s.period_index as number) < 0 ||
        (s.minute !== null && s.minute !== undefined && (!Number.isInteger(s.minute) || (s.minute as number) < 0)) ||
        !finiteNonNegative(s.expected_goals) || !isSha(s.shot_payload_sha256) || !observed) {
      return response(422, { error: "SHOT_ROW_FAILED_VALIDATION", match_id: matchId });
    }
    const coord = (v: unknown) => v === null || v === undefined || (typeof v === "number" && Number.isFinite(v));
    if (!coord(s.x) || !coord(s.y)) return response(422, { error: "SHOT_COORDINATE_INVALID", match_id: matchId });
    rows.push({
      provider: "pitchapi", provider_match_id: matchId, ingestion_run_id: runId,
      shot_key: s.shot_key, period_index: s.period_index, period: typeof s.period === "string" ? s.period : null,
      minute: s.minute === null || s.minute === undefined ? null : s.minute,
      team_id: teamId, player_id: s.player_id === null || s.player_id === undefined ? null : String(s.player_id),
      x: s.x === null || s.x === undefined ? null : s.x,
      y: s.y === null || s.y === undefined ? null : s.y,
      expected_goals: s.expected_goals,
      situation: typeof s.situation === "string" ? s.situation : null,
      result: typeof s.result === "string" ? s.result : null,
      shot_payload_sha256: s.shot_payload_sha256, observed_at_utc: observed
    });
  }
  const writeUrl = url + "/rest/v1/pitchapi_shot_xg_snapshots?on_conflict=provider,provider_match_id,ingestion_run_id,shot_key";
  const writeRes = await fetch(writeUrl, {
    method: "POST",
    headers: { ...headers, prefer: "resolution=ignore-duplicates,return=representation" },
    body: JSON.stringify(rows)
  });
  if (!writeRes.ok) return response(502, { error: "SHOT_XG_WRITE_FAILED", detail: (await writeRes.text()).slice(0, 400) });
  const inserted = await writeRes.json();
  const insertedCount = Array.isArray(inserted) ? inserted.length : 0;
  return response(200, { status: "completed", ingestion_run_id: runId,
    shots_submitted: rows.length, shots_inserted: insertedCount,
    duplicate_shots_ignored: rows.length - insertedCount });
}


async function ingestLineupBatch(body: Record<string, unknown>, url: string, headers: Record<string, string>) {
  const lineups = body.lineups;
  if (!Array.isArray(lineups) || lineups.length < 1 || lineups.length > 200) {
    return response(400, { error: "INVALID_LINEUP_BATCH" });
  }
  const rows = [];
  for (const x of lineups as Array<Record<string, unknown>>) {
    const leagueId = String(x.league_id || "");
    const expectedLeague = ALLOWED_COMPETITIONS.get(leagueId);
    const homeConfirmed = x.home_confirmed;
    const awayConfirmed = x.away_confirmed;
    const expectedStatus = homeConfirmed === true && awayConfirmed === true ? "CONFIRMED_BOTH" :
      homeConfirmed === false && awayConfirmed === false ? "PREDICTED_BOTH" : "MIXED";
    const kickoff = iso(x.kickoff_utc);
    const observed = iso(x.observed_at_utc);
    const validXI = (v: unknown) => Array.isArray(v) && v.length === 11 &&
      v.every((p) => p && typeof p === "object" && typeof (p as Record<string, unknown>).player_id === "string") &&
      new Set(v.map((p) => String((p as Record<string, unknown>).player_id))).size === 11;
    if (!expectedLeague || x.league !== expectedLeague || typeof x.match_id !== "string" ||
        typeof x.home_team_id !== "string" || typeof x.away_team_id !== "string" || x.home_team_id === x.away_team_id ||
        typeof x.home_team !== "string" || typeof x.away_team !== "string" ||
        typeof homeConfirmed !== "boolean" || typeof awayConfirmed !== "boolean" ||
        x.lineup_status !== expectedStatus || !kickoff || !observed || new Date(kickoff) <= new Date(observed) ||
        !validXI(x.home_starters) || !validXI(x.away_starters) ||
        !isSha(x.lineup_payload_sha256) || !isSha(x.match_payload_sha256) ||
        typeof x.source_url !== "string" || !x.source_url.startsWith("https://api.pitchapi.dev/v1/matches/")) {
      return response(422, { error: "LINEUP_ROW_FAILED_VALIDATION", match_id: String(x.match_id || "") });
    }
    rows.push({
      provider: "pitchapi", provider_match_id: x.match_id, league_id: leagueId, league: expectedLeague,
      kickoff_utc: kickoff, observed_at_utc: observed,
      home_team_id: x.home_team_id, home_team: x.home_team,
      away_team_id: x.away_team_id, away_team: x.away_team,
      lineup_status: expectedStatus, home_confirmed: homeConfirmed, away_confirmed: awayConfirmed,
      home_formation: typeof x.home_formation === "string" ? x.home_formation : null,
      away_formation: typeof x.away_formation === "string" ? x.away_formation : null,
      home_lineup_type: typeof x.home_lineup_type === "string" ? x.home_lineup_type : null,
      away_lineup_type: typeof x.away_lineup_type === "string" ? x.away_lineup_type : null,
      home_coach: typeof x.home_coach === "string" ? x.home_coach : null,
      away_coach: typeof x.away_coach === "string" ? x.away_coach : null,
      home_starters: x.home_starters, away_starters: x.away_starters,
      home_bench: Array.isArray(x.home_bench) ? x.home_bench : [],
      away_bench: Array.isArray(x.away_bench) ? x.away_bench : [],
      lineup_payload_sha256: x.lineup_payload_sha256, match_payload_sha256: x.match_payload_sha256,
      source_url: x.source_url
    });
  }
  const runRes = await fetch(url + "/rest/v1/pitchapi_ingestion_runs", {
    method: "POST", headers: { ...headers, prefer: "return=representation" },
    body: JSON.stringify({ source: "pitchapi", started_at: iso(body.created_at_utc) || new Date().toISOString(),
      completed_at: null, status: "started", match_rows: 0, team_strength_rows: 0,
      rejected_rows: Array.isArray(body.rejections) ? body.rejections.length : 0,
      metadata: { schema: body.schema, source_type: "lineups", source_window: body.source_window, submitted_lineups: rows.length } })
  });
  if (!runRes.ok) return response(502, { error: "LINEUP_INGESTION_RUN_CREATE_FAILED" });
  const runRows = await runRes.json();
  const runId = runRows?.[0]?.id;
  if (!runId) return response(502, { error: "LINEUP_INGESTION_RUN_ID_MISSING" });
  const linked = rows.map((r: Record<string, unknown>) => ({ ...r, ingestion_run_id: runId }));
  const writeRes = await fetch(url + "/rest/v1/pitchapi_lineup_snapshots?on_conflict=provider,provider_match_id,observed_at_utc,lineup_payload_sha256", {
    method: "POST", headers: { ...headers, prefer: "resolution=ignore-duplicates,return=representation" },
    body: JSON.stringify(linked)
  });
  if (!writeRes.ok) {
    const detail = (await writeRes.text()).slice(0, 400);
    await fetch(url + "/rest/v1/pitchapi_ingestion_runs?id=eq." + runId, { method: "PATCH", headers,
      body: JSON.stringify({ status: "failed", completed_at: new Date().toISOString(), metadata: {
        schema: body.schema, source_type: "lineups", source_window: body.source_window,
        submitted_lineups: rows.length, inserted_lineups: 0, error: detail
      } }) });
    return response(502, { error: "LINEUP_SNAPSHOT_WRITE_FAILED" });
  }
  const inserted = await writeRes.json();
  const insertedCount = Array.isArray(inserted) ? inserted.length : 0;
  const done = await fetch(url + "/rest/v1/pitchapi_ingestion_runs?id=eq." + runId, { method: "PATCH", headers,
    body: JSON.stringify({ status: "completed", completed_at: new Date().toISOString(), match_rows: insertedCount,
      metadata: { schema: body.schema, source_type: "lineups", source_window: body.source_window, submitted_lineups: rows.length,
        inserted_lineups: insertedCount, duplicate_lineups_ignored: rows.length - insertedCount } }) });
  if (!done.ok) {
    const detail = (await done.text()).slice(0, 400);
    await fetch(url + "/rest/v1/pitchapi_ingestion_runs?id=eq." + runId, { method: "PATCH", headers,
      body: JSON.stringify({ status: "failed", completed_at: new Date().toISOString(), metadata: {
        schema: body.schema, source_type: "lineups", source_window: body.source_window,
        submitted_lineups: rows.length, inserted_lineups: insertedCount, error: detail
      } }) });
    return response(502, { error: "LINEUP_INGESTION_RUN_FINALIZE_FAILED" });
  }
  return response(200, { status: "completed", ingestion_run_id: runId,
    lineups_submitted: rows.length, lineups_inserted: insertedCount,
    duplicate_lineups_ignored: rows.length - insertedCount });
}

Deno.serve(async (req: Request) => {
  if (req.method !== "POST") return response(405, { error: "POST_REQUIRED" });
  const auth = req.headers.get("authorization") || "";
  const token = auth.startsWith("Bearer ") ? auth.slice(7) : "";
  if (!token) return response(401, { error: "GITHUB_OIDC_TOKEN_REQUIRED" });

  try {
    const { payload: claims } = await jwtVerify(token, JWKS, { issuer: "https://token.actions.githubusercontent.com", audience: EXPECTED_AUD });
    if (claims.repository !== EXPECTED_REPO || claims.ref !== EXPECTED_REF || !EXPECTED_WORKFLOWS.has(String(claims.workflow_ref || ""))) {
      return response(403, { error: "GITHUB_WORKFLOW_NOT_AUTHORIZED" });
    }
    const raw = await req.text();
    if (raw.length > 2_000_000) return response(413, { error: "PAYLOAD_TOO_LARGE" });
    const body = JSON.parse(raw);
    const url = Deno.env.get("SUPABASE_URL");
    const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    if (!url || !serviceKey) return response(500, { error: "SUPABASE_SERVER_CREDENTIALS_UNAVAILABLE" });
    const headers = { apikey: serviceKey, authorization: "Bearer " + serviceKey, "content-type": "application/json" };
    if (body?.schema === "pitchapi-shot-xg-v1") {
      return await ingestShotBatch(body, url, headers);
    }
    if (body?.schema === "pitchapi-pre-match-lineup-v1") {
      return await ingestLineupBatch(body, url, headers);
    }
    if (body?.schema !== "pitchapi-match-team-xg-v1" || !Array.isArray(body.matches) || !Array.isArray(body.rejections)) {
      return response(400, { error: "INVALID_NORMALIZED_SCHEMA" });
    }
    if (body.matches.length < 1 || body.matches.length > 500) return response(400, { error: "INVALID_MATCH_COUNT" });

    const rejectionReasons: Record<string, number> = {};
    for (const item of body.rejections) {
      const reason = String(item?.reason || "UNSPECIFIED");
      rejectionReasons[reason] = (rejectionReasons[reason] || 0) + 1;
    }
    const rejectionDiagnostics = (body.rejections as Array<Record<string, unknown>>)
      .filter((item) => ["SHOT_SCHEMA_UNAVAILABLE", "SHOT_DATA_UNAVAILABLE", "SHOT_SCHEMA_INVALID"].includes(String(item.reason)))
      .slice(0, 20)
      .map((item) => ({
        match_id: typeof item.match_id === "string" ? item.match_id : null,
        payload_shape: item.payload_shape && typeof item.payload_shape === "object" ? item.payload_shape : null
      }));
    const leagueCounts: Record<string, number> = {};
    const rows = [];
    for (const m of body.matches) {
      const league = String(m.league || "").trim();
      const leagueId = String(m.league_id || "").trim();
      const expectedLeague = ALLOWED_COMPETITIONS.get(leagueId);
      if (!expectedLeague || league !== expectedLeague) {
        return response(422, { error: "UNAPPROVED_COMPETITION_ID", match_id: String(m.match_id || ""), league_id: leagueId, league });
      }
      if (!m.match_id || !m.home_team_id || !m.away_team_id || m.home_team_id === m.away_team_id ||
          !m.home_team || !m.away_team || !finiteNonNegative(m.home_xg) || !finiteNonNegative(m.away_xg) ||
          !Number.isInteger(m.home_shots) || m.home_shots < 0 || !Number.isInteger(m.away_shots) || m.away_shots < 0 ||
          !Number.isInteger(m.shots_total) || m.shots_total <= 0 || !m.xg_complete ||
          (m.npxg_complete === true && (!finiteNonNegative(m.home_npxg) || !finiteNonNegative(m.away_npxg) ||
            !finiteNonNegative(m.home_penalty_xg) || !finiteNonNegative(m.away_penalty_xg))) ||
          (m.score_complete === true && (!Number.isInteger(m.home_goals) || m.home_goals < 0 ||
            !Number.isInteger(m.away_goals) || m.away_goals < 0)) ||
          !isSha(m.shot_payload_sha256) || !isSha(m.match_payload_sha256) || !iso(m.observed_at_utc)) {
        return response(422, { error: "MATCH_ROW_FAILED_VALIDATION", match_id: String(m.match_id || "") });
      }
      leagueCounts[league] = (leagueCounts[league] || 0) + 1;
      rows.push({
        provider: "pitchapi", provider_match_id: String(m.match_id), league_id: m.league_id ? String(m.league_id) : null,
        league, match_date: typeof m.date === "string" ? m.date.slice(0,10) : null,
        kickoff_utc: kickoff(m.date, m.time_utc), match_status: String(m.status || "finished"),
        home_team_id: String(m.home_team_id), home_team: String(m.home_team),
        away_team_id: String(m.away_team_id), away_team: String(m.away_team),
        home_xg: m.home_xg, away_xg: m.away_xg,
        home_npxg: m.npxg_complete === true ? m.home_npxg : null,
        away_npxg: m.npxg_complete === true ? m.away_npxg : null,
        home_penalty_xg: m.npxg_complete === true ? m.home_penalty_xg : null,
        away_penalty_xg: m.npxg_complete === true ? m.away_penalty_xg : null,
        npxg_complete: m.npxg_complete === true,
        home_goals: m.score_complete === true ? m.home_goals : null,
        away_goals: m.score_complete === true ? m.away_goals : null,
        score_complete: m.score_complete === true,
        home_shots: m.home_shots, away_shots: m.away_shots,
        shots_total: m.shots_total, observed_at_utc: iso(m.observed_at_utc),
        shot_payload_sha256: m.shot_payload_sha256, match_payload_sha256: m.match_payload_sha256,
        xg_complete: true
      });
    }
    if (rows.length === 0) return response(422, { error: "NO_ALLOWED_LEAGUE_MATCH_ROWS" });

    const runRes = await fetch(url + "/rest/v1/pitchapi_ingestion_runs", {
      method: "POST", headers: { ...headers, prefer: "return=representation" },
      body: JSON.stringify({ source: "pitchapi", started_at: iso(body.created_at_utc) || new Date().toISOString(),
        completed_at: null, status: "started", match_rows: 0, team_strength_rows: 0,
        rejected_rows: body.rejections.length, metadata: { schema: body.schema, source_window: body.source_window, github_repository: EXPECTED_REPO, rejection_reasons: rejectionReasons, league_counts: leagueCounts, submitted_match_rows: rows.length, rejection_diagnostics: rejectionDiagnostics } })
    });
    if (!runRes.ok) return response(502, { error: "INGESTION_RUN_CREATE_FAILED", detail: (await runRes.text()).slice(0,500) });
    const runRows = await runRes.json();
    const runId = runRows?.[0]?.id;
    if (!runId) return response(502, { error: "INGESTION_RUN_ID_MISSING" });

    const linkedRows = rows.map((r: Record<string, unknown>) => ({ ...r, ingestion_run_id: runId }));
    const writeRes = await fetch(url + "/rest/v1/pitchapi_match_xg_snapshots?on_conflict=provider,provider_match_id,ingestion_run_id", {
      method: "POST", headers: { ...headers, prefer: "resolution=ignore-duplicates,return=representation" },
      body: JSON.stringify(linkedRows)
    });
    if (!writeRes.ok) {
      await fetch(url + "/rest/v1/pitchapi_ingestion_runs?id=eq." + runId, { method: "PATCH", headers, body: JSON.stringify({ status: "failed", completed_at: new Date().toISOString(), metadata: { error: (await writeRes.text()).slice(0,500) } }) });
      return response(502, { error: "MATCH_XG_WRITE_FAILED" });
    }
    const insertedMatches = await writeRes.json();
    const insertedMatchCount = Array.isArray(insertedMatches) ? insertedMatches.length : 0;
    const featureRes = await fetch(url + "/rest/v1/pitchapi_team_venue_strength_ready?select=*", { method: "GET", headers });
    if (!featureRes.ok) {
      const detail = (await featureRes.text()).slice(0,500);
      await fetch(url + "/rest/v1/pitchapi_ingestion_runs?id=eq." + runId, { method: "PATCH", headers, body: JSON.stringify({ status: "failed", completed_at: new Date().toISOString(), match_rows: rows.length, metadata: { feature_view_error: detail } }) });
      return response(502, { error: "TEAM_FEATURE_VIEW_FAILED" });
    }
    const features = await featureRes.json();
    const featureRows = features.map((f: Record<string, unknown>) => ({ ...f, ingestion_run_id: runId }));
    let insertedFeatureCount = 0;
    if (featureRows.length > 0) {
      const featureWrite = await fetch(url + "/rest/v1/pitchapi_team_venue_strength?on_conflict=league,team_id,venue,source_snapshot_sha256", {
        method: "POST", headers: { ...headers, prefer: "resolution=ignore-duplicates,return=representation" },
        body: JSON.stringify(featureRows)
      });
      if (!featureWrite.ok) {
        const detail = (await featureWrite.text()).slice(0,500);
        await fetch(url + "/rest/v1/pitchapi_ingestion_runs?id=eq." + runId, { method: "PATCH", headers, body: JSON.stringify({ status: "failed", completed_at: new Date().toISOString(), match_rows: rows.length, metadata: { team_feature_write_error: detail } }) });
        return response(502, { error: "TEAM_FEATURE_WRITE_FAILED" });
      }
      const insertedFeatures = await featureWrite.json();
      insertedFeatureCount = Array.isArray(insertedFeatures) ? insertedFeatures.length : 0;
    }
    const doneRes = await fetch(url + "/rest/v1/pitchapi_ingestion_runs?id=eq." + runId, {
      method: "PATCH", headers, body: JSON.stringify({ status: "completed", completed_at: new Date().toISOString(), match_rows: insertedMatchCount, team_strength_rows: insertedFeatureCount, rejected_rows: body.rejections.length, metadata: { schema: body.schema, source_window: body.source_window, github_repository: EXPECTED_REPO, rejection_reasons: rejectionReasons, league_counts: leagueCounts, submitted_match_rows: rows.length, duplicate_match_rows_ignored: rows.length - insertedMatchCount, submitted_team_strength_rows: featureRows.length, duplicate_team_strength_rows_ignored: featureRows.length - insertedFeatureCount, rejection_diagnostics: rejectionDiagnostics } })
    });
    if (!doneRes.ok) return response(502, { error: "INGESTION_RUN_FINALIZE_FAILED" });
    return response(200, { status: "completed", ingestion_run_id: runId, matches_inserted: insertedMatchCount, duplicate_matches_ignored: rows.length - insertedMatchCount, team_strength_rows_inserted: insertedFeatureCount, duplicate_team_features_ignored: featureRows.length - insertedFeatureCount, rejected_rows: body.rejections.length, rejection_reasons: rejectionReasons });
  } catch (_e) {
    return response(401, { error: "OIDC_OR_REQUEST_VALIDATION_FAILED" });
  }
});
