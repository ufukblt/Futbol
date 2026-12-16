import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createRemoteJWKSet, jwtVerify } from "npm:jose@5.9.6";
import { createClient } from "npm:@supabase/supabase-js@2";

const JWKS = createRemoteJWKSet(new URL("https://token.actions.githubusercontent.com/.well-known/jwks"));
const EXPECTED_AUD = "supabase-form-forecast-audit-ingest";
const EXPECTED_REPO = "ufukblt/Futbol";
const EXPECTED_REF = "refs/heads/main";
const EXPECTED_WORKFLOW = "ufukblt/Futbol/.github/workflows/daily-free-snapshot.yml@refs/heads/main";
const FORM_MODEL_VERSION = "form-v1-last5-chronological-freshness-guard";
const FORM_SCOPE = "FORM_ONLY_UNTIL_XG_SOURCE_IS_POINT_IN_TIME_AND_RIGHTS_CLEARED";
const HEX_64 = /^[0-9a-f]{64}$/;

function response(status: number, body: Record<string, unknown>) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json", "cache-control": "no-store" },
  });
}

function stableStringify(value: unknown): string {
  if (value === null || typeof value !== "object") {
    const encoded = JSON.stringify(value);
    if (encoded === undefined) throw new Error("UNSUPPORTED_JSON_VALUE");
    return encoded;
  }
  if (Array.isArray(value)) return "[" + value.map(stableStringify).join(",") + "]";
  const obj = value as Record<string, unknown>;
  const keys = Object.keys(obj).sort();
  return "{" + keys.map((key) => JSON.stringify(key) + ":" + stableStringify(obj[key])).join(",") + "}";
}

async function sha256Hex(value: unknown): Promise<string> {
  const bytes = new TextEncoder().encode(stableStringify(value));
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest)).map((b) => b.toString(16).padStart(2, "0")).join("");
}

function timestamp(value: unknown): number {
  if (typeof value !== "string") return NaN;
  return Date.parse(value);
}

function isIntScore(value: unknown): value is number {
  return typeof value === "number" && Number.isInteger(value) && value >= 0 && value <= 30;
}

Deno.serve(async (req: Request) => {
  if (req.method !== "POST") return response(405, { error: "POST_REQUIRED" });
  const auth = req.headers.get("authorization") || "";
  const token = auth.startsWith("Bearer ") ? auth.slice(7) : "";
  if (!token) return response(401, { error: "GITHUB_OIDC_TOKEN_REQUIRED" });

  try {
    const { payload: claims } = await jwtVerify(token, JWKS, {
      issuer: "https://token.actions.githubusercontent.com",
      audience: EXPECTED_AUD,
    });
    if (
      claims.repository !== EXPECTED_REPO ||
      claims.ref !== EXPECTED_REF ||
      claims.workflow_ref !== EXPECTED_WORKFLOW ||
      !["push", "schedule", "workflow_dispatch"].includes(String(claims.event_name))
    ) {
      return response(403, { error: "GITHUB_WORKFLOW_NOT_AUTHORIZED" });
    }

    const raw = await req.text();
    if (raw.length > 2_000_000) return response(413, { error: "PAYLOAD_TOO_LARGE" });
    const body = JSON.parse(raw);
    if (body?.schema !== "form-post-match-audits-v1" || !Array.isArray(body.audits)) {
      return response(400, { error: "INVALID_FORM_AUDIT_SCHEMA" });
    }
    if (body.audits.length < 1 || body.audits.length > 100) {
      return response(400, { error: "AUDIT_BATCH_SIZE_OUT_OF_RANGE" });
    }

    const url = Deno.env.get("SUPABASE_URL");
    const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    if (!url || !serviceKey) return response(500, { error: "SUPABASE_SERVER_CREDENTIALS_UNAVAILABLE" });
    const supabase = createClient(url, serviceKey, { auth: { persistSession: false, autoRefreshToken: false } });

    const validated: Array<Record<string, unknown>> = [];
    const now = Date.now();
    for (let i = 0; i < body.audits.length; i++) {
      const audit = body.audits[i] as Record<string, unknown>;
      const forecastId = String(audit.forecast_id || "");
      const lockedHash = String(audit.locked_record_sha256 || "");
      const auditHash = String(audit.audit_sha256 || "");
      const actual = (audit.actual_result || {}) as Record<string, unknown>;

      if (!/^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/.test(forecastId) || !HEX_64.test(lockedHash) || !HEX_64.test(auditHash)) {
        return response(400, { error: "INVALID_AUDIT_ID_OR_HASH", index: i });
      }
      if (
        actual.source !== "ESPN" ||
        !actual.source_event_id ||
        !isIntScore(actual.home) ||
        !isIntScore(actual.away) ||
        audit.note !== "Audit only. Locked prediction is not modified."
      ) {
        return response(400, { error: "INVALID_ACTUAL_RESULT", index: i, forecast_id: forecastId });
      }

      const auditForHash = { ...audit };
      delete auditForHash.audit_sha256;
      const computedAuditHash = await sha256Hex(auditForHash);
      if (computedAuditHash !== auditHash) {
        return response(400, { error: "AUDIT_SHA256_MISMATCH", index: i, forecast_id: forecastId });
      }

      const { data: lock, error: lockError } = await supabase
        .from("football_forecast_locks")
        .select("forecast_id,source_event_id,league,model_version,record_sha256,input_cutoff_utc,created_at_utc,locked_at_utc,kickoff_utc,source_snapshot_ids,predictions,data_quality")
        .eq("forecast_id", forecastId)
        .maybeSingle();
      if (lockError) return response(502, { error: "LOCK_LOOKUP_FAILED", detail: lockError.message });
      if (!lock) return response(404, { error: "LOCK_NOT_FOUND", index: i, forecast_id: forecastId });
      if (lock.model_version !== FORM_MODEL_VERSION) {
        return response(403, { error: "NOT_A_FORM_ONLY_LOCK", index: i, forecast_id: forecastId });
      }
      if (lock.record_sha256 !== lockedHash || String(lock.source_event_id) !== String(actual.source_event_id)) {
        return response(409, { error: "LOCK_HASH_OR_EVENT_MISMATCH", index: i, forecast_id: forecastId });
      }
      const predictions = (lock.predictions || {}) as Record<string, unknown>;
      const quality = (lock.data_quality || {}) as Record<string, unknown>;
      if (
        !predictions.form ||
        predictions.xg !== null ||
        predictions.harman50 !== null ||
        quality.model_scope !== FORM_SCOPE ||
        String(quality.same_day_history_excluded).toLowerCase() !== "true" ||
        !Array.isArray(lock.source_snapshot_ids) ||
        lock.source_snapshot_ids.length < 3
      ) {
        return response(403, { error: "FORM_ONLY_LOCK_GUARD_FAILED", index: i, forecast_id: forecastId });
      }

      const cutoff = timestamp(lock.input_cutoff_utc);
      const created = timestamp(lock.created_at_utc);
      const locked = timestamp(lock.locked_at_utc);
      const kickoff = timestamp(lock.kickoff_utc);
      const snapshotAt = timestamp(actual.source_snapshot_created_at_utc);
      const auditedAt = timestamp(audit.audited_at_utc);
      if (
        ![cutoff, created, locked, kickoff, snapshotAt, auditedAt].every(Number.isFinite) ||
        !(cutoff <= created && created <= locked && locked < kickoff && kickoff <= snapshotAt && snapshotAt <= auditedAt) ||
        auditedAt > now + 120_000
      ) {
        return response(400, { error: "AUDIT_TIMESTAMP_ORDER_INVALID", index: i, forecast_id: forecastId });
      }
      validated.push(audit);
    }

    let inserted = 0;
    let duplicates = 0;
    for (const audit of validated) {
      const forecastId = String(audit.forecast_id);
      const { data: existing, error: existingError } = await supabase
        .from("football_forecast_audits")
        .select("audit_sha256")
        .eq("forecast_id", forecastId)
        .maybeSingle();
      if (existingError) return response(502, { error: "EXISTING_AUDIT_LOOKUP_FAILED", detail: existingError.message });
      if (existing) {
        if (existing.audit_sha256 === audit.audit_sha256) {
          duplicates++;
          continue;
        }
        return response(409, { error: "IMMUTABLE_AUDIT_CONFLICT", forecast_id: forecastId });
      }

      const { error: insertError } = await supabase.from("football_forecast_audits").insert({
        forecast_id: audit.forecast_id,
        locked_record_sha256: audit.locked_record_sha256,
        actual_result: audit.actual_result,
        audited_at_utc: audit.audited_at_utc,
        audit_sha256: audit.audit_sha256,
      });
      if (insertError) {
        if (insertError.code === "23505") {
          const { data: raced } = await supabase.from("football_forecast_audits")
            .select("audit_sha256").eq("forecast_id", forecastId).maybeSingle();
          if (raced?.audit_sha256 === audit.audit_sha256) {
            duplicates++;
            continue;
          }
        }
        return response(502, { error: "FORM_AUDIT_INSERT_FAILED", forecast_id: forecastId, detail: insertError.message });
      }
      inserted++;
    }

    return response(200, { status: "FORM_AUDITS_INGESTED", received: validated.length, inserted, duplicates });
  } catch (e) {
    return response(401, { error: "GITHUB_OIDC_VERIFICATION_FAILED", detail: String(e).slice(0, 300) });
  }
});
