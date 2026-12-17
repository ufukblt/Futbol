import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createRemoteJWKSet, jwtVerify } from "npm:jose@5.9.6";

const JWKS = createRemoteJWKSet(new URL("https://token.actions.githubusercontent.com/.well-known/jwks"));
const AUD = "supabase-form-forecast-lock-ingest";
const REPO = "ufukblt/Futbol";
const REF = "refs/heads/main";
const LEGACY_WORKFLOW = "ufukblt/Futbol/.github/workflows/daily-free-snapshot.yml@refs/heads/main";
const RIGHTS_WORKFLOW = "ufukblt/Futbol/.github/workflows/private-strikerapi-results-fixtures.yml@refs/heads/main";
const LEGACY_SCOPE = "FORM_ONLY_UNTIL_XG_SOURCE_IS_POINT_IN_TIME_AND_RIGHTS_CLEARED";
const RIGHTS_SCOPE = "FORM_ONLY_STRIKERAPI_OPENFOOTBALL_CC0_RIGHTS_CLEARED";
const SLUGS: Record<string,string> = {
  "Premier League":"soccer","La Liga":"laliga","Bundesliga":"bundesliga","Serie A":"seriea","Ligue 1":"ligue1"
};
const LEAGUES = new Set(Object.keys(SLUGS));

function out(status:number, body:Record<string,unknown>) {
  return new Response(JSON.stringify(body),{status,headers:{"content-type":"application/json","cache-control":"no-store"}});
}
function iso(v:unknown):string|null {
  if(typeof v!=="string") return null;
  const d=new Date(v); return Number.isNaN(d.getTime())?null:d.toISOString();
}
function sorted(v:any):any {
  if(Array.isArray(v)) return v.map(sorted);
  if(v&&typeof v==="object") { const o:Record<string,any>={}; for(const k of Object.keys(v).sort()) o[k]=sorted(v[k]); return o; }
  return v;
}
function equal(a:any,b:any):boolean { return JSON.stringify(sorted(a))===JSON.stringify(sorted(b)); }
async function hash(s:string):Promise<string> {
  const b=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(s));
  return [...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,"0")).join("");
}
function validForm(v:any):boolean {
  if(!v||typeof v!=="object"||typeof v.score!=="string"||!/^\d{1,2}-\d{1,2}$/.test(v.score)) return false;
  const keys=["lambda_home","lambda_away","p_home","p_draw","p_away","score_probability"];
  if(!keys.every(k=>typeof v[k]==="number"&&Number.isFinite(v[k]))) return false;
  const sum=v.p_home+v.p_draw+v.p_away;
  return v.lambda_home>0&&v.lambda_away>0&&v.p_home>=0&&v.p_draw>=0&&v.p_away>=0&&
    v.score_probability>=0&&v.score_probability<=1&&Math.abs(sum-1)<=0.002;
}

async function loadSnapshot(base:string,key:string,endpoint:string,league:string,identity:string,ms:number,digest:string) {
  const retrieved=new Date(ms).toISOString();
  const q=new URLSearchParams({
    select:"endpoint,league,identity,retrieved_at_utc,payload_sha256,canonical_payload,request_params",
    endpoint:"eq."+endpoint,league:"eq."+league,identity:"eq."+identity,
    retrieved_at_utc:"eq."+retrieved,payload_sha256:"eq."+digest,limit:"1"
  });
  const res=await fetch(base+"/rest/v1/strikerapi_private_snapshots?"+q.toString(),{
    headers:{apikey:key,authorization:"Bearer "+key}
  });
  if(!res.ok) throw new Error("SNAPSHOT_QUERY_FAILED_"+endpoint);
  const rows=await res.json();
  if(!Array.isArray(rows)||rows.length!==1) throw new Error("SNAPSHOT_NOT_FOUND_"+endpoint);
  const row=rows[0];
  if(await hash(String(row.canonical_payload||""))!==digest) throw new Error("SNAPSHOT_CONTENT_HASH_MISMATCH_"+endpoint);
  let payload:any; try{payload=JSON.parse(row.canonical_payload);}catch{throw new Error("SNAPSHOT_JSON_INVALID_"+endpoint);}
  return {row,payload,retrieved};
}

async function verifySources(lock:any,base:string,key:string,cache:Map<string,Promise<any>>) {
  const ids=lock.source_snapshot_ids as string[];
  if(!Array.isArray(ids)||ids.length!==3) throw new Error("SOURCE_COUNT_NOT_THREE");
  const striker=ids.filter(x=>x.startsWith("strikerapi_list_games:"));
  const open=ids.filter(x=>x.startsWith("openfootball_results:"));
  if(striker.length!==2||open.length!==1) throw new Error("SOURCE_TYPES_INVALID");
  const slug=SLUGS[lock.league];
  const expected=["2026_"+slug+"_final","2026_"+slug+"_scheduled"];
  const loaded:any[]=[];
  for(const id of striker) {
    const m=id.match(/^strikerapi_list_games:([A-Za-z0-9_-]+):(\d{13}):([0-9a-f]{64})$/);
    if(!m||!expected.includes(m[1])) throw new Error("STRIKERAPI_SOURCE_ID_INVALID");
    const identity=m[1], ms=Number(m[2]), digest=m[3];
    if(!Number.isSafeInteger(ms)) throw new Error("STRIKERAPI_SOURCE_TIME_INVALID");
    if(!cache.has(id)) cache.set(id,loadSnapshot(base,key,"list_games",lock.league,identity,ms,digest));
    const s=await cache.get(id);
    const status=identity.endsWith("_final")?"final":"scheduled";
    if(s.row.request_params?.season!==2026||s.row.request_params?.stage!=="league"||s.row.request_params?.status!==status)
      throw new Error("STRIKERAPI_REQUEST_PARAMS_INVALID");
    if(Date.parse(s.retrieved)>Date.parse(lock.input_cutoff_utc)||Date.parse(s.retrieved)>Date.parse(lock.created_at_utc))
      throw new Error("STRIKERAPI_SNAPSHOT_AFTER_CUTOFF");
    const games=s.payload?.data?.games;
    if(!Array.isArray(games)) throw new Error("STRIKERAPI_GAMES_MISSING");
    loaded.push({identity,games});
  }
  const finals=loaded.find(x=>x.identity.endsWith("_final"));
  const scheduled=loaded.find(x=>x.identity.endsWith("_scheduled"));
  if(!finals||!scheduled||!finals.games.some((g:any)=>String(g.status).toLowerCase()==="final"))
    throw new Error("STRIKERAPI_FINAL_RESULTS_MISSING");
  const eventId=String(lock.source_event_id||"").replace(/^strikerapi-2026:/,"");
  if(!eventId||eventId===lock.source_event_id) throw new Error("STRIKERAPI_EVENT_ID_INVALID");
  const fixture=scheduled.games.find((g:any)=>String(g.game_id)===eventId);
  if(!fixture||String(fixture.status).toLowerCase()!=="scheduled"||
     iso(fixture.starts_at)!==iso(lock.kickoff_utc)||
     String(fixture.home?.name||"")!==lock.home||String(fixture.away?.name||"")!==lock.away||
     String(fixture.home?.team_id||"")!==String(lock.data_quality.provider_home_team_id||"")||
     String(fixture.away?.team_id||"")!==String(lock.data_quality.provider_away_team_id||""))
    throw new Error("TARGET_FIXTURE_MISMATCH");

  const om=open[0].match(/^openfootball_results:2014_15_to_2025_26:(\d{13}):([0-9a-f]{64})$/);
  if(!om) throw new Error("OPENFOOTBALL_SOURCE_ID_INVALID");
  const oms=Number(om[1]), omhash=om[2];
  if(!Number.isSafeInteger(oms)) throw new Error("OPENFOOTBALL_TIME_INVALID");
  if(!cache.has(open[0])) cache.set(open[0],loadSnapshot(base,key,"openfootball_results",lock.league,"2014_15_to_2025_26",oms,omhash));
  const os=await cache.get(open[0]);
  if(Date.parse(os.retrieved)>Date.parse(lock.input_cutoff_utc)||Date.parse(os.retrieved)>Date.parse(lock.created_at_utc))
    throw new Error("OPENFOOTBALL_AFTER_CUTOFF");
  const p=os.payload;
  if(p?.schema!=="openfootball-cc0-league-results-v1"||p?.license!=="CC0-1.0"||
     p?.identity!=="2014_15_to_2025_26"||p?.league!==lock.league||
     !Array.isArray(p?.results)||p.results.length===0||
     p.results.some((r:any)=>r.source!=="OpenFootball"||r.league!==lock.league||String(r.date)>"2026-06-30"))
    throw new Error("OPENFOOTBALL_CC0_PAYLOAD_INVALID");
}

Deno.serve(async(req:Request)=>{
  if(req.method!=="POST") return out(405,{error:"POST_REQUIRED"});
  const auth=req.headers.get("authorization")||"";
  const token=auth.startsWith("Bearer ")?auth.slice(7):"";
  if(!token) return out(401,{error:"GITHUB_OIDC_TOKEN_REQUIRED"});
  try {
    const {payload:claims}=await jwtVerify(token,JWKS,{issuer:"https://token.actions.githubusercontent.com",audience:AUD});
    const workflow=String(claims.workflow_ref||"");
    if(claims.repository!==REPO||claims.ref!==REF||![LEGACY_WORKFLOW,RIGHTS_WORKFLOW].includes(workflow)||
       !["schedule","workflow_dispatch","push"].includes(String(claims.event_name||"")))
      return out(403,{error:"GITHUB_WORKFLOW_NOT_AUTHORIZED"});
    const raw=await req.text();
    if(raw.length>5_000_000) return out(413,{error:"PAYLOAD_TOO_LARGE"});
    const body=JSON.parse(raw);
    if(body?.schema!=="form-forecast-locks-v1"||!Array.isArray(body.locks)||body.locks.length>200)
      return out(400,{error:"INVALID_LOCK_SCHEMA"});
    const base=Deno.env.get("SUPABASE_URL"), key=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    if(!base||!key) return out(500,{error:"SERVER_CREDENTIALS_UNAVAILABLE"});
    const rows:any[]=[];
    const cache=new Map<string,Promise<any>>();
    for(const item of body.locks) {
      const lock=item?.lock||item;
      const canonicalJson=item?.lock?item.canonical_json:null;
      const kickoff=iso(lock.kickoff_utc),cutoff=iso(lock.input_cutoff_utc);
      const created=iso(lock.created_at_utc),locked=iso(lock.locked_at_utc);
      const p=lock.predictions||{},snaps=lock.source_snapshot_ids,scope=lock.data_quality?.model_scope;
      if(typeof lock.forecast_id!=="string"||!/^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/.test(lock.forecast_id)||
         typeof lock.source_event_id!=="string"||!lock.source_event_id||!LEAGUES.has(lock.league)||
         typeof lock.home!=="string"||typeof lock.away!=="string"||!lock.home||!lock.away||
         !kickoff||!cutoff||!created||!locked||
         !(Date.parse(cutoff)<=Date.parse(created)&&Date.parse(created)<=Date.parse(locked)&&Date.parse(locked)<Date.parse(kickoff))||
         Date.parse(locked)>Date.now()+120000||Date.now()-Date.parse(locked)>24*60*60*1000||
         typeof lock.model_version!=="string"||!validForm(p.form)||p.xg!==null||p.harman50!==null||
         !Array.isArray(snaps)||snaps.length<3||!snaps.every((s:unknown)=>typeof s==="string"&&/:[0-9a-f]{64}$/.test(s))||
         typeof lock.record_sha256!=="string"||!/^[0-9a-f]{64}$/.test(lock.record_sha256)||
         !lock.data_quality||lock.data_quality.same_day_history_excluded!==true)
        return out(422,{error:"LOCK_VALIDATION_FAILED",forecast_id:String(lock.forecast_id||"")});

      if(scope===RIGHTS_SCOPE) {
        if(workflow!==RIGHTS_WORKFLOW||lock.model_version!=="form-v2-strikerapi-openfootball-cc0"||
           lock.data_quality.open_matchday_used!==false||lock.data_quality.espn_used!==false||
           lock.data_quality.pitchapi_used!==false||lock.data_quality.xg_provider_used!==false||
           !item?.lock||typeof canonicalJson!=="string")
          return out(422,{error:"RIGHTS_CLEARED_LOCK_SCOPE_INVALID",forecast_id:lock.forecast_id});
        const unhashed={...lock}; delete unhashed.record_sha256;
        if(await hash(canonicalJson)!==lock.record_sha256)
          return out(422,{error:"LOCK_CANONICAL_HASH_MISMATCH",forecast_id:lock.forecast_id});
        let parsed:any; try{parsed=JSON.parse(canonicalJson);}catch{
          return out(422,{error:"LOCK_CANONICAL_JSON_INVALID",forecast_id:lock.forecast_id});
        }
        if(!equal(parsed,unhashed))
          return out(422,{error:"LOCK_CANONICAL_RECORD_MISMATCH",forecast_id:lock.forecast_id});
        try { await verifySources(lock,base,key,cache); } catch(e) {
          return out(422,{error:"RIGHTS_CLEARED_SOURCE_VALIDATION_FAILED",forecast_id:lock.forecast_id,detail:String(e).slice(0,300)});
        }
      } else if(scope===LEGACY_SCOPE) {
        if(workflow!==LEGACY_WORKFLOW) return out(403,{error:"LEGACY_LOCK_WORKFLOW_NOT_AUTHORIZED"});
      } else return out(422,{error:"UNKNOWN_MODEL_SCOPE",forecast_id:lock.forecast_id});

      rows.push({
        forecast_id:lock.forecast_id,source_event_id:lock.source_event_id,league:lock.league,
        home:lock.home,away:lock.away,kickoff_utc:kickoff,input_cutoff_utc:cutoff,
        created_at_utc:created,locked_at_utc:locked,model_version:lock.model_version,
        predictions:p,source_snapshot_ids:snaps,data_quality:lock.data_quality,record_sha256:lock.record_sha256
      });
    }
    if(rows.length===0) return out(200,{submitted:0,created:0,duplicates:0,status:"NO_NEW_LOCKS"});
    const write=await fetch(base+"/rest/v1/football_forecast_locks?on_conflict=forecast_id",{
      method:"POST",headers:{apikey:key,authorization:"Bearer "+key,"content-type":"application/json",
      prefer:"resolution=ignore-duplicates,return=representation"},body:JSON.stringify(rows)
    });
    if(!write.ok) return out(502,{error:"FORECAST_LOCK_WRITE_FAILED",detail:(await write.text()).slice(0,500)});
    const inserted=await write.json();
    const rightsRows=rows.flatMap(lock=>lock.source_snapshot_ids.map((id:string)=>{
      const striker=id.startsWith("strikerapi_list_games:");
      const open=id.startsWith("openfootball_results:");
      if(!striker&&!open) throw new Error("RIGHTS_AUDIT_SOURCE_UNEXPECTED");
      return {
        forecast_id:lock.forecast_id,
        source_name:striker?"strikerapi_list_games":"openfootball_results",
        source_snapshot_id:id,
        rights_status:striker
          ?"STRIKERAPI_TERMS_ALLOW_OWN_MODEL_TRAINING_AND_COMMERCIAL_DERIVED_OUTPUTS"
          :"CC0-1.0_PUBLIC_DOMAIN",
        commercial_use_permitted:true,
        decision:"ALLOW",
        evidence:{
          model_scope:RIGHTS_SCOPE,
          provider_terms_url:striker?"https://strikerapi.com/docs/usage-rights":"https://github.com/openfootball/football.json",
          license:open?"CC0-1.0":"StrikerAPI service terms",
          raw_data_redistribution_allowed:open,
          raw_data_redistribution_restriction:striker?"No raw dataset/feed/file/API redistribution":"CC0 public domain",
          account_must_remain_open:striker,
          local_gambling_law_compliance_required:striker,
          league_rights_granted:false,
          source_snapshot_id:id
        },
        audited_at_utc:new Date().toISOString()
      };
    }));
    const rightsWrite=await fetch(base+"/rest/v1/forecast_lock_rights_audits?on_conflict=forecast_id,source_snapshot_id",{
      method:"POST",headers:{apikey:key,authorization:"Bearer "+key,"content-type":"application/json",
      prefer:"resolution=ignore-duplicates,return=minimal"},body:JSON.stringify(rightsRows)
    });
    if(!rightsWrite.ok) return out(502,{error:"RIGHTS_AUDIT_WRITE_FAILED",detail:(await rightsWrite.text()).slice(0,500)});
    return out(200,{submitted:rows.length,created:Array.isArray(inserted)?inserted.length:0,
      duplicates:rows.length-(Array.isArray(inserted)?inserted.length:0),
      rights_audits_submitted:rightsRows.length,status:"APPEND_ONLY_FORM_LOCKS_AND_RIGHTS_AUDITS_STORED"});
  } catch(e) { return out(401,{error:"GITHUB_OIDC_VERIFICATION_FAILED",detail:String(e).slice(0,300)}); }
});
