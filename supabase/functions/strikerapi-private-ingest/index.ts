import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createRemoteJWKSet, jwtVerify } from "npm:jose@5.9.6";

const JWKS = createRemoteJWKSet(new URL("https://token.actions.githubusercontent.com/.well-known/jwks"));
const EXPECTED_AUD = "supabase-strikerapi-lineup-ingest";
const EXPECTED_REPO = "ufukblt/Futbol";
const EXPECTED_REF = "refs/heads/main";
const EXPECTED_WORKFLOWS = new Set([
  "ufukblt/Futbol/.github/workflows/private-strikerapi-lineup-availability.yml@refs/heads/main",
  "ufukblt/Futbol/.github/workflows/private-strikerapi-season-prior-xg.yml@refs/heads/main",
  "ufukblt/Futbol/.github/workflows/private-strikerapi-season-shotmap.yml@refs/heads/main",
  "ufukblt/Futbol/.github/workflows/private-strikerapi-results-fixtures.yml@refs/heads/main"
]);
const LEAGUES = new Set(["Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1"]);
const COSTS: Record<string, number> = {
  get_data_status: 1, list_games: 2, get_schedule: 2, get_availability: 10, get_lineups: 5, get_team_stats: 5, get_shot_map: 10, list_games: 2, openfootball_results: 0
};

function response(status: number, body: Record<string, unknown>) {
  return new Response(JSON.stringify(body), {
    status, headers: { "content-type": "application/json", "cache-control": "no-store" }
  });
}
function iso(value: unknown): string | null {
  if (typeof value !== "string") return null;
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? null : d.toISOString();
}
function hex(bytes: ArrayBuffer): string {
  return [...new Uint8Array(bytes)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
async function sha256(value: string): Promise<string> {
  return hex(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value)));
}

Deno.serve(async (req: Request) => {
  if (!["GET", "POST"].includes(req.method)) return response(405, { error: "GET_OR_POST_REQUIRED" });
  const auth = req.headers.get("authorization") || "";
  const token = auth.startsWith("Bearer ") ? auth.slice(7) : "";
  if (!token) return response(401, { error: "GITHUB_OIDC_TOKEN_REQUIRED" });

  try {
    const { payload: claims } = await jwtVerify(token, JWKS, {
      issuer: "https://token.actions.githubusercontent.com", audience: EXPECTED_AUD
    });
    if (claims.repository !== EXPECTED_REPO || claims.ref !== EXPECTED_REF ||
        !EXPECTED_WORKFLOWS.has(String(claims.workflow_ref || "")) ||
        !["push", "workflow_dispatch", "schedule"].includes(String(claims.event_name || ""))) {
      return response(403, { error: "GITHUB_WORKFLOW_NOT_AUTHORIZED" });
    }

    if (req.method === "GET") {
      const endpoint = new URL(req.url).searchParams.get("endpoint");
      if (endpoint !== "get_shot_map") {
        return response(400, { error: "UNSUPPORTED_INDEX_ENDPOINT" });
      }
      const url = Deno.env.get("SUPABASE_URL");
      const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
      if (!url || !serviceKey) return response(500, { error: "SERVER_CREDENTIALS_UNAVAILABLE" });
      const indexResponse = await fetch(
        url + "/rest/v1/strikerapi_private_snapshots?select=identity&endpoint=eq.get_shot_map&order=retrieved_at_utc.desc&limit=10000",
        { headers: { apikey: serviceKey, authorization: "Bearer " + serviceKey } }
      );
      if (!indexResponse.ok) {
        return response(502, { error: "PRIVATE_SNAPSHOT_INDEX_READ_FAILED" });
      }
      const indexRows = await indexResponse.json();
      const identities = Array.isArray(indexRows)
        ? [...new Set(indexRows.map((row: Record<string, unknown>) => String(row.identity || "")).filter(Boolean))]
        : [];
      return response(200, { status: "completed", endpoint, identities });
    }

    const raw = await req.text();
    if (raw.length > 8_000_000) return response(413, { error: "PAYLOAD_TOO_LARGE" });
    const body = JSON.parse(raw);
    if (body?.schema !== "strikerapi-private-snapshots-v1" ||
        !Array.isArray(body.snapshots) || body.snapshots.length < 1 || body.snapshots.length > 100) {
      return response(400, { error: "INVALID_SNAPSHOT_BATCH" });
    }

    const runId = crypto.randomUUID();
    const rows = [];
    for (const s of body.snapshots as Array<Record<string, unknown>>) {
      const endpoint = String(s.endpoint || "");
      const cost = COSTS[endpoint];
      const league = s.league === null || s.league === undefined ? null : String(s.league);
      const identity = String(s.identity || "");
      const retrieved = iso(s.retrieved_at_utc);
      const kickoff = s.kickoff_utc === null || s.kickoff_utc === undefined ? null : iso(s.kickoff_utc);
      const params = s.request_params;
      const status = s.http_status;
      const credits = s.credits_charged;
      const payload = s.canonical_payload;
      const digest = String(s.payload_sha256 || "");
      const bytes = s.payload_bytes;
      if (cost === undefined || !identity || identity.length > 200 ||
          (league !== null && !LEAGUES.has(league)) ||
          !retrieved || !params || typeof params !== "object" || Array.isArray(params) ||
          status !== 200 || credits !== cost ||
          typeof payload !== "string" || payload.length < 2 || payload.length > 1_000_000 ||
          !/^[0-9a-f]{64}$/.test(digest) ||
          !Number.isInteger(bytes) || bytes !== new TextEncoder().encode(payload).length ||
          (endpoint === "get_data_status" && league !== null) ||
          (endpoint !== "get_data_status" && league === null) ||
          (endpoint === "get_lineups" && (!kickoff || new Date(kickoff) <= new Date(retrieved))) ||
          (endpoint !== "get_lineups" && kickoff !== null)) {
        return response(422, { error: "SNAPSHOT_ROW_FAILED_VALIDATION", endpoint, identity });
      }
      if (await sha256(payload) !== digest) {
        return response(422, { error: "SNAPSHOT_HASH_MISMATCH", endpoint, identity });
      }
      try { JSON.parse(payload); } catch {
        return response(422, { error: "SNAPSHOT_PAYLOAD_INVALID_JSON", endpoint, identity });
      }
      rows.push({
        ingestion_run_id: runId, endpoint, league, identity, kickoff_utc: kickoff,
        retrieved_at_utc: retrieved, request_params: params, http_status: status,
        credits_charged: credits, canonical_payload: payload,
        payload_sha256: digest, payload_bytes: bytes
      });
    }

    const url = Deno.env.get("SUPABASE_URL");
    const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    if (!url || !serviceKey) return response(500, { error: "SERVER_CREDENTIALS_UNAVAILABLE" });
    const headers = {
      apikey: serviceKey, authorization: "Bearer " + serviceKey,
      "content-type": "application/json",
      prefer: "resolution=ignore-duplicates,return=representation"
    };
    const writeUrl = url + "/rest/v1/strikerapi_private_snapshots?on_conflict=endpoint,identity,retrieved_at_utc,payload_sha256&select=endpoint,identity,retrieved_at_utc,payload_sha256";
    const written = await fetch(writeUrl, { method: "POST", headers, body: JSON.stringify(rows) });
    if (!written.ok) return response(502, { error: "PRIVATE_SNAPSHOT_WRITE_FAILED", detail: (await written.text()).slice(0, 500) });
    const inserted = await written.json();
    const count = Array.isArray(inserted) ? inserted.length : 0;
    return response(200, {
      status: "completed", ingestion_run_id: runId,
      snapshots_submitted: rows.length, snapshots_inserted: count,
      duplicates_ignored: rows.length - count,
      payloads_persisted_privately: true
    });
  } catch (_error) {
    return response(401, { error: "OIDC_OR_REQUEST_VALIDATION_FAILED" });
  }
});