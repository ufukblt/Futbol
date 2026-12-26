import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createRemoteJWKSet, jwtVerify } from "npm:jose@5.9.6";
const JWKS = createRemoteJWKSet(new URL("https://token.actions.githubusercontent.com/.well-known/jwks"));
const EXPECTED_AUD = "supabase-pitchapi-history";
const EXPECTED_REPO = "ufukblt/Futbol";
const EXPECTED_REF = "refs/heads/main";
const EXPECTED_WORKFLOW = "ufukblt/Futbol/.github/workflows/pitchapi-live-verification.yml@refs/heads/main";
const ALLOWED_LEAGUE_IDS = ["l_4WFCIZ", "l_0ErfuF", "l_1Isor4", "l_0ALvwF", "l_3FJFUl"];
function response(status: number, body: Record<string, unknown>) {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });
}
function validDate(value: unknown): value is string {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const d = new Date(value + "T00:00:00Z");
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === value;
}
Deno.serve(async (req: Request) => {
  if (req.method !== "POST") return response(405, { error: "POST_REQUIRED" });
  const auth = req.headers.get("authorization") || "";
  const token = auth.startsWith("Bearer ") ? auth.slice(7) : "";
  if (!token) return response(401, { error: "GITHUB_OIDC_TOKEN_REQUIRED" });
  try {
    const { payload: claims } = await jwtVerify(token, JWKS, { issuer: "https://token.actions.githubusercontent.com", audience: EXPECTED_AUD });
    if (claims.repository !== EXPECTED_REPO || claims.ref !== EXPECTED_REF || claims.workflow_ref !== EXPECTED_WORKFLOW) return response(403, { error: "GITHUB_WORKFLOW_NOT_AUTHORIZED" });
    const raw = await req.text();
    if (raw.length > 20_000) return response(413, { error: "REQUEST_TOO_LARGE" });
    const body = JSON.parse(raw);
    if (body?.schema !== "pitchapi-history-read-v1" || !validDate(body.from_date) || !validDate(body.to_date) || body.from_date > body.to_date) return response(400, { error: "INVALID_HISTORY_REQUEST" });
    const from = new Date(body.from_date + "T00:00:00Z").getTime();
    const to = new Date(body.to_date + "T00:00:00Z").getTime();
    if ((to - from) / 86_400_000 > 180) return response(400, { error: "DATE_RANGE_EXCEEDS_180_DAYS" });
    const url = Deno.env.get("SUPABASE_URL");
    const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    if (!url || !serviceKey) return response(500, { error: "SUPABASE_SERVER_CREDENTIALS_UNAVAILABLE" });
    const select = ["provider_match_id","league_id","league","match_date","kickoff_utc","match_status","home_team_id","home_team","away_team_id","away_team","home_xg","away_xg","home_npxg","away_npxg","home_penalty_xg","away_penalty_xg","home_goals","away_goals","score_complete","home_shots","away_shots","shots_total","observed_at_utc","shot_payload_sha256","match_payload_sha256","xg_complete","npxg_complete"].join(",");
    const params = new URLSearchParams({
      select,
      and: "(match_date.gte." + body.from_date + ",match_date.lte." + body.to_date + ")",
      kickoff_utc: "lt." + new Date().toISOString(),
      match_status: "in.(finished,ended,full_time)",
      league_id: "in.(" + ALLOWED_LEAGUE_IDS.join(",") + ")",
      order: "match_date.asc,kickoff_utc.asc,id.asc",
    });
    const headers = { apikey: serviceKey, authorization: "Bearer " + serviceKey, accept: "application/json" };
    async function fetchAllRows(table: string) {
      const pageSize = 500, maxRows = 10_000;
      const rows: Record<string, unknown>[] = [];
      for (let offset = 0; offset < maxRows; offset += pageSize) {
        const pageHeaders = { ...headers, range: `${offset}-${offset + pageSize - 1}` };
        const res = await fetch(url + `/rest/v1/${table}?` + params.toString(), { headers: pageHeaders });
        if (!res.ok) return { ok: false, rows, detail: (await res.text()).slice(0, 500) };
        const batch = await res.json();
        if (!Array.isArray(batch)) return { ok: false, rows, detail: "NON_ARRAY_PAGE" };
        rows.push(...batch);
        if (batch.length < pageSize) return { ok: true, rows, detail: "" };
      }
      return { ok: false, rows, detail: "HISTORY_RAW_ROW_LIMIT_REACHED" };
    }
    const [canonicalResult, snapshotResult] = await Promise.all([fetchAllRows("pitchapi_match_xg"), fetchAllRows("pitchapi_match_xg_snapshots")]);
    if (!canonicalResult.ok) return response(502, { error: "PITCHAPI_CANONICAL_HISTORY_QUERY_FAILED", detail: canonicalResult.detail, rows_read: canonicalResult.rows.length });
    if (!snapshotResult.ok) return response(502, { error: "PITCHAPI_SNAPSHOT_HISTORY_QUERY_FAILED", detail: snapshotResult.detail, rows_read: snapshotResult.rows.length });
    const canonicalRows = canonicalResult.rows, snapshotRows = snapshotResult.rows;
    if (canonicalRows.length + snapshotRows.length > 10_000) return response(413, { error: "HISTORY_ROW_LIMIT_REACHED", canonical_rows: canonicalRows.length, snapshot_rows: snapshotRows.length });
    const grouped = new Map<string, Record<string, unknown>[]>();
    let duplicateObservations = 0;
    for (const [sourceTable, batch] of [["pitchapi_match_xg", canonicalRows], ["pitchapi_match_xg_snapshots", snapshotRows]] as [string, Record<string, unknown>[]][]) {
      for (const r of batch) {
        const id = String(r.provider_match_id || "");
        if (!id) return response(502, { error: "HISTORY_MATCH_ID_MISSING" });
        const version = { ...r, __source_table: sourceTable };
        const versions = grouped.get(id) || [];
        versions.push(version);
        grouped.set(id, versions);
      }
    }
    const conflicts: string[] = [];
    for (const [id, versions] of grouped.entries()) {
      duplicateObservations += Math.max(0, versions.length - 1);
      const hashes = new Set(versions.map(r =>
        String(r.shot_payload_sha256 || "") + ":" + String(r.match_payload_sha256 || "")
      ));
      if (hashes.size > 1) conflicts.push(id);
    }
    const conflictSet = new Set(conflicts);
    // Fail closed per match: never select the newest payload when either the
    // shot-level or match-summary SHA changed. Quarantined IDs are omitted
    // from model history and returned as explicit rejections.
    const rows = [...grouped.entries()]
      .filter(([id]) => !conflictSet.has(id))
      .map(([, versions]) => {
        versions.sort((a,b) => Date.parse(String(a.observed_at_utc || "")) - Date.parse(String(b.observed_at_utc || "")));
        return versions[versions.length - 1];
      })
      .sort((a,b) => String(a.match_date).localeCompare(String(b.match_date)) || String(a.kickoff_utc).localeCompare(String(b.kickoff_utc)));
    if (rows.length >= 2_000) return response(413, { error: "HISTORY_UNIQUE_MATCH_LIMIT_REACHED", rows: rows.length });
    const matches = rows.map((r: Record<string, unknown>) => ({
      match_id: String(r.provider_match_id), league_id: String(r.league_id), league: String(r.league),
      date: String(r.match_date), time_utc: String(r.kickoff_utc), status: String(r.match_status),
      home_goals: r.score_complete === true ? r.home_goals : null, away_goals: r.score_complete === true ? r.away_goals : null, score_complete: r.score_complete === true,
      home_team_id: String(r.home_team_id), home_team: String(r.home_team), away_team_id: String(r.away_team_id), away_team: String(r.away_team),
      home_xg: Number(r.home_xg), away_xg: Number(r.away_xg),
      home_npxg: r.npxg_complete === true ? r.home_npxg : null, away_npxg: r.npxg_complete === true ? r.away_npxg : null,
      home_penalty_xg: r.npxg_complete === true ? r.home_penalty_xg : null, away_penalty_xg: r.npxg_complete === true ? r.away_penalty_xg : null,
      npxg_complete: r.npxg_complete === true, home_shots: Number(r.home_shots), away_shots: Number(r.away_shots), shots_total: Number(r.shots_total),
      source: "pitchapi_shot_expected_goals", observed_at_utc: String(r.observed_at_utc),
      shot_payload_sha256: String(r.shot_payload_sha256), match_payload_sha256: String(r.match_payload_sha256), xg_complete: r.xg_complete === true,
    }));
    return response(200, {
      schema: "pitchapi-match-team-xg-v1", created_at_utc: new Date().toISOString(),
      source_window: { from_date: body.from_date, to_date: body.to_date, origin: "private_supabase_history" },
      matches_normalized: matches.length, matches_rejected: conflicts.length, matches, rejections: conflicts.map(id => ({
        match_id: id, reason: "PAYLOAD_HASH_CONFLICT_QUARANTINED",
        conflicting_versions: (grouped.get(id) || []).map(r => ({
          source_table: String(r.__source_table || ""),
          shot_payload_sha256: String(r.shot_payload_sha256 || ""),
          match_payload_sha256: String(r.match_payload_sha256 || ""),
          observed_at_utc: String(r.observed_at_utc || ""),
        })),
      })),
      source: "private_pitchapi_match_xg_history_plus_append_only_snapshots",
      history_diagnostics: { canonical_rows: canonicalRows.length, snapshot_rows: snapshotRows.length, raw_observations: canonicalRows.length + snapshotRows.length, raw_unique_match_ids: grouped.size, unique_matches: rows.length, duplicate_observations: duplicateObservations, payload_hash_conflicts: conflicts.length, conflict_match_ids: conflicts, quarantined_match_count: conflicts.length },
    });
  } catch (_e) { return response(401, { error: "OIDC_OR_REQUEST_VALIDATION_FAILED" }); }
});