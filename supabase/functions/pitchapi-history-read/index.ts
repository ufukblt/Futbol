import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createRemoteJWKSet, jwtVerify } from "npm:jose@5.9.6";
const JWKS = createRemoteJWKSet(new URL("https://token.actions.githubusercontent.com/.well-known/jwks"));
const EXPECTED_AUD = "supabase-pitchapi-history";
const EXPECTED_REPO = "ufukblt/Futbol";
const EXPECTED_REF = "refs/heads/main";
const EXPECTED_WORKFLOW = "ufukblt/Futbol/.github/workflows/pitchapi-live-verification.yml@refs/heads/main";
const ALLOWED_LEAGUE_IDS = ["l_4WFCIZ", "l_0ErfuF", "l_1Isor4", "l_0ALvwF", "l_3FJFUl"];
const HASH_RE = /^[0-9a-f]{64}$/;
const XG_TOLERANCE = 0.000001;

function response(status: number, body: Record<string, unknown>) {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });
}
function validDate(value: unknown): value is string {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const d = new Date(value + "T00:00:00Z");
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === value;
}
function near(a: number, b: number) {
  return Number.isFinite(a) && Number.isFinite(b) && Math.abs(a - b) <= XG_TOLERANCE;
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
    async function fetchAllRows(table: string, query: URLSearchParams, maxRows = 10_000) {
      const pageSize = 500;
      const rows: Record<string, unknown>[] = [];
      for (let offset = 0; offset < maxRows; offset += pageSize) {
        const pageHeaders = { ...headers, range: `${offset}-${offset + pageSize - 1}` };
        const res = await fetch(url + `/rest/v1/${table}?` + query.toString(), { headers: pageHeaders });
        if (!res.ok) return { ok: false, rows, detail: (await res.text()).slice(0, 500) };
        const batch = await res.json();
        if (!Array.isArray(batch)) return { ok: false, rows, detail: "NON_ARRAY_PAGE" };
        rows.push(...batch);
        if (batch.length < pageSize) return { ok: true, rows, detail: "" };
      }
      return { ok: false, rows, detail: "HISTORY_RAW_ROW_LIMIT_REACHED" };
    }
    const [canonicalResult, snapshotResult] = await Promise.all([
      fetchAllRows("pitchapi_match_xg", params),
      fetchAllRows("pitchapi_match_xg_snapshots", params),
    ]);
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

    const conflictIds: string[] = [];
    for (const [id, versions] of grouped.entries()) {
      duplicateObservations += Math.max(0, versions.length - 1);
      const hashes = new Set(versions.map(r => String(r.shot_payload_sha256 || "") + ":" + String(r.match_payload_sha256 || "")));
      if (hashes.size > 1) conflictIds.push(id);
    }

    // Read shot rows only for IDs with revised payloads. The latest match version
    // is accepted only when its exact shot hash reproduces both shot counts and
    // both match-level xG totals. All older snapshots remain immutable in storage.
    const revisionResolutions: Record<string, unknown>[] = [];
    const unresolvedConflicts: string[] = [];
    const shotRowsById = new Map<string, Record<string, unknown>[]>();
    if (conflictIds.length > 0) {
      if (conflictIds.some(id => !/^[A-Za-z0-9_-]{1,80}$/.test(id))) return response(502, { error: "INVALID_PROVIDER_MATCH_ID_FOR_SHOT_AUDIT" });
      const shotParams = new URLSearchParams({
        select: "provider_match_id,shot_payload_sha256,shot_key,team_id,expected_goals",
        provider_match_id: "in.(" + conflictIds.join(",") + ")",
        order: "provider_match_id.asc,shot_payload_sha256.asc,shot_key.asc",
      });
      const shotResult = await fetchAllRows("pitchapi_shot_xg_snapshots", shotParams);
      if (!shotResult.ok) return response(502, { error: "PITCHAPI_REVISION_SHOT_AUDIT_QUERY_FAILED", detail: shotResult.detail, rows_read: shotResult.rows.length });

      // Deduplicate repeated ingestion observations by match + payload hash + shot key.
      const deduped = new Map<string, Record<string, unknown>>();
      const duplicateSignatures = new Map<string, Set<string>>();
      for (const shot of shotResult.rows) {
        const id = String(shot.provider_match_id || "");
        const hash = String(shot.shot_payload_sha256 || "");
        const key = String(shot.shot_key || "");
        if (!id || !HASH_RE.test(hash) || !key) return response(502, { error: "INVALID_SHOT_SNAPSHOT_IDENTITY" });
        const composite = id + "\u0000" + hash + "\u0000" + key;
        const signature = String(shot.team_id || "") + "\u0000" + String(shot.expected_goals);
        const signatures = duplicateSignatures.get(composite) || new Set<string>();
        signatures.add(signature);
        duplicateSignatures.set(composite, signatures);
        if (!deduped.has(composite)) deduped.set(composite, shot);
      }
      for (const [composite, shot] of deduped.entries()) {
        const id = String(shot.provider_match_id);
        const rows = shotRowsById.get(id) || [];
        rows.push(shot);
        shotRowsById.set(id, rows);
      }

      for (const id of conflictIds) {
        const versions = grouped.get(id) || [];
        versions.sort((a,b) => Date.parse(String(a.observed_at_utc || "")) - Date.parse(String(b.observed_at_utc || "")));
        const latest = versions[versions.length - 1];
        const latestHash = String(latest.shot_payload_sha256 || "");
        const exactShots = (shotRowsById.get(id) || []).filter(s => String(s.shot_payload_sha256) === latestHash);
        const signaturesValid = exactShots.every(s => {
          const key = id + "\u0000" + latestHash + "\u0000" + String(s.shot_key);
          return (duplicateSignatures.get(key)?.size || 0) === 1;
        });
        let homeCount = 0, awayCount = 0, otherTeamCount = 0, homeXg = 0, awayXg = 0;
        for (const shot of exactShots) {
          const teamId = String(shot.team_id || "");
          const xg = Number(shot.expected_goals);
          if (!Number.isFinite(xg) || xg < 0) { otherTeamCount++; continue; }
          if (teamId === String(latest.home_team_id)) { homeCount++; homeXg += xg; }
          else if (teamId === String(latest.away_team_id)) { awayCount++; awayXg += xg; }
          else otherTeamCount++;
        }
        const expectedHomeShots = Number(latest.home_shots);
        const expectedAwayShots = Number(latest.away_shots);
        const valid = HASH_RE.test(latestHash)
          && exactShots.length > 0
          && signaturesValid
          && otherTeamCount === 0
          && homeCount === expectedHomeShots
          && awayCount === expectedAwayShots
          && exactShots.length === Number(latest.shots_total)
          && near(homeXg, Number(latest.home_xg))
          && near(awayXg, Number(latest.away_xg));
        const versionMap = new Map<string, { shot_payload_sha256: string; match_payload_sha256: string; first_seen: string; last_seen: string; source_tables: Set<string> }>();
        for (const v of versions) {
          const h = String(v.shot_payload_sha256 || "");
          const mh = String(v.match_payload_sha256 || "");
          const versionKey = h + ":" + mh;
          const observed = String(v.observed_at_utc || "");
          const existing = versionMap.get(versionKey);
          if (existing) {
            if (observed < existing.first_seen) existing.first_seen = observed;
            if (observed > existing.last_seen) existing.last_seen = observed;
            existing.source_tables.add(String(v.__source_table || ""));
          } else {
            versionMap.set(versionKey, {
              shot_payload_sha256: h,
              match_payload_sha256: mh,
              first_seen: observed,
              last_seen: observed,
              source_tables: new Set([String(v.__source_table || "")]),
            });
          }
        }
        const versionAudit = [...versionMap.values()]
          .sort((a,b) => a.first_seen.localeCompare(b.first_seen))
          .map(v => {
            const exact = (shotRowsById.get(id) || []).filter(s => String(s.shot_payload_sha256) === v.shot_payload_sha256);
            return {
              shot_payload_sha256: v.shot_payload_sha256,
              match_payload_sha256: v.match_payload_sha256,
              first_seen: v.first_seen,
              last_seen: v.last_seen,
              source_tables: [...v.source_tables].sort(),
              exact_hash_shot_rows: exact.length,
              shot_details_available: exact.length > 0,
            };
          });
        const audit = {
          match_id: id,
          decision: valid ? "LATEST_VERSION_VERIFIED_BY_EXACT_HASH_SHOT_COUNTS_AND_XG" : "QUARANTINED_LATEST_VERSION_FAILED_EXACT_HASH_SHOT_AUDIT",
          version_count: versionAudit.length,
          versions: versionAudit,
          selected_latest: { shot_payload_sha256: latestHash, match_payload_sha256: String(latest.match_payload_sha256 || ""), observed_at_utc: String(latest.observed_at_utc || "") },
          latest_validation: {
            exact_hash_shot_rows: exactShots.length,
            home_shots_expected: expectedHomeShots,
            home_shots_observed: homeCount,
            away_shots_expected: expectedAwayShots,
            away_shots_observed: awayCount,
            home_xg_expected: Number(latest.home_xg),
            home_xg_from_shots: Number(homeXg.toFixed(6)),
            away_xg_expected: Number(latest.away_xg),
            away_xg_from_shots: Number(awayXg.toFixed(6)),
            duplicate_shot_payload_conflicts: signaturesValid ? 0 : 1,
            unknown_team_or_invalid_xg_rows: otherTeamCount,
            valid,
          },
          older_versions_with_exact_shot_details: versionAudit.filter(v => (v.shot_payload_sha256 !== latestHash || v.match_payload_sha256 !== String(latest.match_payload_sha256 || "")) && v.shot_details_available).length,
        };
        revisionResolutions.push(audit);
        if (!valid) unresolvedConflicts.push(id);
      }
    }

    const unresolvedSet = new Set(unresolvedConflicts);
    const rows = [...grouped.entries()]
      .filter(([id]) => !unresolvedSet.has(id))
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
      matches_normalized: matches.length,
      matches_rejected: unresolvedConflicts.length,
      matches,
      revision_resolutions: revisionResolutions,
      rejections: unresolvedConflicts.map(id => ({
        match_id: id,
        reason: "PAYLOAD_HASH_CONFLICT_QUARANTINED",
        conflicting_versions: revisionResolutions.find(r => r.match_id === id)?.versions || [],
      })),
      source: "private_pitchapi_match_xg_history_plus_append_only_snapshots",
      history_diagnostics: {
        canonical_rows: canonicalRows.length,
        snapshot_rows: snapshotRows.length,
        raw_observations: canonicalRows.length + snapshotRows.length,
        raw_unique_match_ids: grouped.size,
        unique_matches: rows.length,
        duplicate_observations: duplicateObservations,
        payload_hash_conflicts: conflictIds.length,
        resolved_payload_revisions: revisionResolutions.filter(r => r.decision === "LATEST_VERSION_VERIFIED_BY_EXACT_HASH_SHOT_COUNTS_AND_XG").length,
        unresolved_payload_conflicts: unresolvedConflicts.length,
        conflict_match_ids: conflictIds,
        quarantined_match_count: unresolvedConflicts.length,
      },
    });
  } catch (_e) { return response(401, { error: "OIDC_OR_REQUEST_VALIDATION_FAILED" }); }
});
