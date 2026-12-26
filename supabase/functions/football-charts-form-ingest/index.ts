import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createRemoteJWKSet, jwtVerify } from "npm:jose@5.9.6";
import { createClient } from "npm:@supabase/supabase-js@2";

const JWKS = createRemoteJWKSet(new URL("https://token.actions.githubusercontent.com/.well-known/jwks"));
const AUD = "supabase-football-charts-form-ingest";
const REPO = "ufukblt/Futbol";
const REF = "refs/heads/main";
const WORKFLOW = "ufukblt/Futbol/.github/workflows/football-charts-form-ingest.yml@refs/heads/main";
const LEAGUES: Record<string,string> = {
  "premier":"Premier League",
  "spain1":"La Liga",
  "germany1":"Bundesliga",
  "italy1":"Serie A",
  "france1":"Ligue 1",
};
const HEX64 = /^[0-9a-f]{64}$/;

function out(status:number, body:Record<string,unknown>) {
  return new Response(JSON.stringify(body), {status, headers:{"content-type":"application/json","cache-control":"no-store"}});
}
function stable(value:any):string {
  if(value===null || typeof value!=="object") return JSON.stringify(value);
  if(Array.isArray(value)) return "["+value.map(stable).join(",")+"]";
  return "{"+Object.keys(value).sort().map(k=>JSON.stringify(k)+":"+stable(value[k])).join(",")+"}";
}
async function hash(value:any):Promise<string> {
  const bytes=new TextEncoder().encode(stable(value));
  const digest=await crypto.subtle.digest("SHA-256",bytes);
  return [...new Uint8Array(digest)].map(b=>b.toString(16).padStart(2,"0")).join("");
}
function validTime(v:any):boolean {
  return typeof v==="string" && Number.isFinite(Date.parse(v)) && /Z$/.test(v);
}
function parseScore(v:any):[number,number]|null {
  if(typeof v!=="string") return null;
  const m=v.match(/^(\d{1,2}):(\d{1,2})$/);
  if(!m) return null;
  const h=Number(m[1]),a=Number(m[2]);
  return h<=30 && a<=30 ? [h,a] : null;
}
function optionalHT(v:any):[number|null,number|null] {
  const s=parseScore(v); return s ? s : [null,null];
}

Deno.serve(async(req:Request)=>{
  if(req.method!=="POST") return out(405,{error:"POST_REQUIRED"});
  const auth=req.headers.get("authorization")||"";
  const token=auth.startsWith("Bearer ")?auth.slice(7):"";
  if(!token) return out(401,{error:"GITHUB_OIDC_REQUIRED"});
  try {
    const {payload:claims}=await jwtVerify(token,JWKS,{issuer:"https://token.actions.githubusercontent.com",audience:AUD});
    if(claims.repository!==REPO || claims.ref!==REF || claims.workflow_ref!==WORKFLOW ||
       !["schedule","workflow_dispatch"].includes(String(claims.event_name||"")))
      return out(403,{error:"GITHUB_WORKFLOW_NOT_AUTHORIZED"});
    const raw=await req.text();
    if(raw.length>5_000_000) return out(413,{error:"PAYLOAD_TOO_LARGE"});
    const body=JSON.parse(raw);
    if(body?.schema!=="football-charts-results-v1" || body?.season!=="2026-2027" ||
       body?.attribution!=="Data by football-charts.com" || !validTime(body.observed_at_utc) ||
       !Array.isArray(body.leagues) || body.leagues.length!==5)
      return out(400,{error:"INVALID_INGEST_SCHEMA"});
    const observed=Date.parse(body.observed_at_utc);
    if(observed>Date.now()+120000 || observed<Date.now()-30*60*1000)
      return out(400,{error:"OBSERVATION_TIME_OUT_OF_RANGE"});
    const expectedBase=new Set(Object.keys(LEAGUES));
    const seen=new Set<string>();
    const rows:any[]=[];
    for(const batch of body.leagues) {
      const code=String(batch.league_code||"");
      if(!expectedBase.has(code) || seen.has(code) || batch.league!==LEAGUES[code] ||
         batch.season!=="2026-2027" || batch.attribution!=="Data by football-charts.com" ||
         !HEX64.test(String(batch.source_snapshot_sha256||"")) ||
         !batch.raw_response || typeof batch.raw_response!=="object" ||
         batch.raw_response.league!==code || batch.raw_response.season!=="2026-2027" ||
         !Array.isArray(batch.raw_response.matches) || !Array.isArray(batch.matches) ||
         batch.matches.length<1 || batch.matches.length>500 ||
         typeof batch.source_url!=="string" || !batch.source_url.startsWith("https://"))
        return out(400,{error:"INVALID_LEAGUE_BATCH",league_code:code});
      seen.add(code);
      if(await hash(batch.raw_response)!==batch.source_snapshot_sha256)
        return out(400,{error:"SOURCE_SNAPSHOT_HASH_MISMATCH",league_code:code});
      const rawById=new Map<string,any>();
      for(const m of batch.raw_response.matches) {
        if(!m || m.id===undefined || m.id===null) return out(400,{error:"RAW_MATCH_ID_MISSING",league_code:code});
        const id=String(m.id);
        if(rawById.has(id)) return out(400,{error:"DUPLICATE_RAW_MATCH_ID",league_code:code,provider_match_id:id});
        rawById.set(id,m);
      }
      const seenIds=new Set<string>();
      for(const item of batch.matches) {
        const m=item?.raw_match;
        if(!m || m.id===undefined || m.id===null) return out(400,{error:"MATCH_ID_MISSING",league_code:code});
        const id=String(m.id);
        if(seenIds.has(id) || !rawById.has(id)) return out(400,{error:"MATCH_SET_INVALID",league_code:code,provider_match_id:id});
        seenIds.add(id);
        if(stable(rawById.get(id))!==stable(m)) return out(400,{error:"RAW_MATCH_PAYLOAD_MISMATCH",league_code:code,provider_match_id:id});
        if(await hash(m)!==item.match_payload_sha256) return out(400,{error:"MATCH_PAYLOAD_HASH_MISMATCH",league_code:code,provider_match_id:id});
        const score=parseScore(m.score);
        if(!score || !m.homeTeam || !m.awayTeam || m.homeTeam===m.awayTeam ||
           !validTime(m.kickoff_utc) || Date.parse(m.kickoff_utc)>=observed ||
           typeof m.date!=="string" || !/^\d{4}-\d{2}-\d{2}$/.test(m.date))
          return out(400,{error:"MATCH_RESULT_INVALID",league_code:code,provider_match_id:id});
        const [htHome,htAway]=optionalHT(m.ht_result);
        const firstGoal=m.first_goal_time===null || m.first_goal_time===undefined ? null : Number(m.first_goal_time);
        if(firstGoal!==null && (!Number.isInteger(firstGoal)||firstGoal<0||firstGoal>130))
          return out(400,{error:"FIRST_GOAL_MINUTE_INVALID",league_code:code,provider_match_id:id});
        rows.push({
          provider:"football_charts_free_form",
          provider_match_id:id,
          league:batch.league,
          league_code:code,
          season:"2026-2027",
          match_date:m.date,
          kickoff_utc:new Date(m.kickoff_utc).toISOString(),
          home_team:String(m.homeTeam),
          away_team:String(m.awayTeam),
          home_goals:score[0],
          away_goals:score[1],
          ht_home_goals:htHome,
          ht_away_goals:htAway,
          first_goal_minute:firstGoal,
          stage:typeof m.stage==="string"?m.stage:null,
          source_url:batch.source_url,
          attribution:"Data by football-charts.com",
          observed_at_utc:new Date(observed).toISOString(),
          source_snapshot_sha256:batch.source_snapshot_sha256,
          match_payload_sha256:item.match_payload_sha256,
          raw_match_payload:m,
        });
      }
      if(seenIds.size!==rawById.size) return out(400,{error:"MATCH_BATCH_INCOMPLETE",league_code:code});
    }
    if(seen.size!==5) return out(400,{error:"FIVE_LEAGUE_COVERAGE_REQUIRED"});
    const url=Deno.env.get("SUPABASE_URL"), key=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    if(!url||!key) return out(500,{error:"SUPABASE_SERVER_CREDENTIALS_UNAVAILABLE"});
    const supabase=createClient(url,key,{auth:{persistSession:false,autoRefreshToken:false}});
    const batchSize=500;
    let inserted=0,duplicates=0;
    for(let i=0;i<rows.length;i+=batchSize) {
      const part=rows.slice(i,i+batchSize);
      const {data,error}=await supabase.from("football_charts_match_result_snapshots")
        .upsert(part,{onConflict:"provider,provider_match_id,match_payload_sha256",ignoreDuplicates:true})
        .select("id");
      if(error) return out(502,{error:"APPEND_ONLY_INSERT_FAILED",detail:error.message.slice(0,400)});
      const count=Array.isArray(data)?data.length:0;
      inserted+=count; duplicates+=part.length-count;
    }
    return out(200,{status:"FOOTBALL_CHARTS_RESULTS_INGESTED",received:rows.length,inserted,duplicates,
      leagues:[...seen],observed_at_utc:new Date(observed).toISOString(),
      provider_probabilities_used:false,xg_fields_used:false});
  } catch(e) {
    return out(401,{error:"GITHUB_OIDC_VERIFICATION_FAILED",detail:String(e).slice(0,300)});
  }
});
