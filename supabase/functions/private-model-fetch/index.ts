import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createRemoteJWKSet, jwtVerify } from "npm:jose@5.9.6";

const JWKS = createRemoteJWKSet(new URL("https://token.actions.githubusercontent.com/.well-known/jwks"));
const EXPECTED_AUD = "supabase-private-model-fetch";
const EXPECTED_REPO = "ufukblt/Futbol";
const EXPECTED_REF = "refs/heads/main";
const EXPECTED_WORKFLOW = "ufukblt/Futbol/.github/workflows/daily-free-snapshot.yml@refs/heads/main";
const BUCKET = "private-model-vault";
const OBJECT = "canonical/2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx";

function json(status: number, body: Record<string, unknown>) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json", "cache-control": "no-store" },
  });
}

function hex(bytes: ArrayBuffer): string {
  return [...new Uint8Array(bytes)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

Deno.serve(async (req: Request) => {
  if (req.method !== "POST") return json(405, { error: "POST_REQUIRED" });

  const auth = req.headers.get("authorization") || "";
  const token = auth.startsWith("Bearer ") ? auth.slice(7) : "";
  if (!token) return json(401, { error: "GITHUB_OIDC_TOKEN_REQUIRED" });

  try {
    const { payload: claims } = await jwtVerify(token, JWKS, {
      issuer: "https://token.actions.githubusercontent.com",
      audience: EXPECTED_AUD,
    });

    if (
      claims.repository !== EXPECTED_REPO ||
      claims.ref !== EXPECTED_REF ||
      claims.workflow_ref !== EXPECTED_WORKFLOW ||
      !["schedule", "workflow_dispatch", "push"].includes(String(claims.event_name || ""))
    ) {
      return json(403, { error: "GITHUB_WORKFLOW_NOT_AUTHORIZED" });
    }

    const supabaseUrl = Deno.env.get("SUPABASE_URL");
    const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    if (!supabaseUrl || !serviceKey) return json(500, { error: "SERVER_CREDENTIALS_UNAVAILABLE" });

    const objectUrl = supabaseUrl + "/storage/v1/object/authenticated/" +
      BUCKET + "/" + OBJECT.split("/").map(encodeURIComponent).join("/");
    const stored = await fetch(objectUrl, {
      method: "GET",
      headers: { apikey: serviceKey, authorization: "Bearer " + serviceKey },
    });

    if (stored.status === 404) return json(404, { error: "PRIVATE_MODEL_NOT_UPLOADED" });
    if (!stored.ok) return json(502, { error: "PRIVATE_MODEL_STORAGE_READ_FAILED", status: stored.status });

    const bytes = await stored.arrayBuffer();
    if (bytes.byteLength < 100_000 || bytes.byteLength > 10_485_760) {
      return json(422, { error: "PRIVATE_MODEL_SIZE_OUT_OF_RANGE", bytes: bytes.byteLength });
    }

    const digest = await crypto.subtle.digest("SHA-256", bytes);
    return new Response(bytes, {
      status: 200,
      headers: {
        "content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "content-disposition": 'attachment; filename="canonical_model.xlsx"',
        "cache-control": "no-store, private",
        "x-model-sha256": hex(digest),
        "x-model-bytes": String(bytes.byteLength),
      },
    });
  } catch (_error) {
    return json(401, { error: "GITHUB_OIDC_VERIFICATION_FAILED" });
  }
});
