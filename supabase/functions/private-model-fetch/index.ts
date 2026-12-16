import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createRemoteJWKSet, jwtVerify } from "npm:jose@5.9.6";

const JWKS = createRemoteJWKSet(new URL("https://token.actions.githubusercontent.com/.well-known/jwks"));
const EXPECTED_AUD = "supabase-private-model-fetch";
const EXPECTED_REPO = "ufukblt/Futbol";
const EXPECTED_REF = "refs/heads/main";
const EXPECTED_WORKFLOW = "ufukblt/Futbol/.github/workflows/daily-free-snapshot.yml@refs/heads/main";
const BUCKET = "private-model-vault";
const OBJECT = "Untitled folder/2026_27_Futbol_Model_Merkezi_v11_ZAMAN_DUYARLI_TAKIM_GUCU.xlsx";
const EXPECTED_BYTES = 827342;
const EXPECTED_SHA256 = "20d12d701f64a0117461baedb4227410a090c152de518a07169cceed56e936d2";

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

    if (!stored.ok) {
      const storageError = await stored.text();
      const missingObject = stored.status === 404 ||
        (stored.status === 400 && /NoSuchKey|not_found|Object not found/i.test(storageError));
      if (missingObject) return json(404, { error: "PRIVATE_MODEL_NOT_UPLOADED" });
      return json(502, { error: "PRIVATE_MODEL_STORAGE_READ_FAILED", status: stored.status });
    }

    const bytes = await stored.arrayBuffer();
    const digest = await crypto.subtle.digest("SHA-256", bytes);
    const actualSha = hex(digest);
    if (bytes.byteLength !== EXPECTED_BYTES || actualSha !== EXPECTED_SHA256) {
      return json(409, { error: "PRIVATE_MODEL_HASH_MISMATCH", bytes: bytes.byteLength, sha256: actualSha });
    }

    return new Response(bytes, {
      status: 200,
      headers: {
        "content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "content-disposition": 'attachment; filename="canonical_model.xlsx"',
        "cache-control": "no-store, private",
        "x-model-sha256": actualSha,
        "x-model-bytes": String(bytes.byteLength),
      },
    });
  } catch (_error) {
    return json(401, { error: "GITHUB_OIDC_VERIFICATION_FAILED" });
  }
});