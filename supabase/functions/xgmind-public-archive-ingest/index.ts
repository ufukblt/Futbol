import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createRemoteJWKSet, jwtVerify } from "npm:jose@5.9.6";

const JWKS=createRemoteJWKSet(new URL("https://token.actions.githubusercontent.com/.well-known/jwks"));
const REPO="ufukblt/Futbol";
const ALLOWED_REFS=new Set(["refs/heads/main","refs/heads/v65/autonomous-gap-closure-20261227"]);
const ALLOWED_WORKFLOW_REFS=new Set([
  "ufukblt/Futbol/.github/workflows/xgmind-public-archive-ingest.yml@refs/heads/main",
  "ufukblt/Futbol/.github/workflows/xgmind-public-archive-ingest.yml@refs/heads/v65/autonomous-gap-closure-20261227",
]);
const SOURCE_REPO="ddzyx/xgmind-football-xg-dataset";
const SOURCE_PATH="data/european_football_xg_matches.csv";
const PROVIDER="xgmind_public_archive";
const LICENSE="CC-BY-4.0";
const ATTRIBUTION="XG Mind";
const reply=(status:number,body:Record<string,unknown>)=>new Response(JSON.stringify(body),{status,headers:{"content-type":"application/json","cache-control":"no-store"}});

async function sourceCommitDate(commitSha:string):Promise<string>{
  const response=await fetch("https://api.github.com/repos/"+SOURCE_REPO+"/commits/"+commitSha,{
    headers:{"accept":"application/vnd.github+json","user-agent":"Futbol-XGMind-Archive-Provenance/1.0","x-github-api-version":"2022-11-28"}
  });
  if(!response.ok) throw new Error("SOURCE_COMMIT_LOOKUP_FAILED_"+response.status);
  const payload=await response.json();
  const value=payload?.commit?.committer?.date??payload?.commit?.author?.date;
  if(typeof value!=="string"||Number.isNaN(Date.parse(value))) throw new Error("SOURCE_COMMIT_DATE_MISSING");
  return new Date(value).toISOString();
}

Deno.serve(async(req:Request)=>{
  if(req.method!=="POST") return reply(405,{error:"POST_REQUIRED"});
  const auth=req.headers.get("authorization")||"", token=auth.startsWith("Bearer ")?auth.slice(7):"";
  if(!token) return reply(401,{error:"OIDC_REQUIRED"});
  try{
    const {payload:c}=await jwtVerify(token,JWKS,{issuer:"https://token.actions.githubusercontent.com",audience:"supabase-xgmind-archive-ingest"});
    if(c.repository!==REPO||!ALLOWED_REFS.has(String(c.ref||""))||!ALLOWED_WORKFLOW_REFS.has(String(c.workflow_ref||"")))
      return reply(403,{error:"WORKFLOW_NOT_AUTHORIZED"});

    const raw=await req.text();
    if(raw.length>4_000_000) return reply(413,{error:"PAYLOAD_TOO_LARGE"});
    const b=JSON.parse(raw);
    const snapshotSha=String(b.snapshot_sha256||"").toLowerCase();
    const gitBlobSha=String(b.source_git_blob_sha||"").toLowerCase();
    const gitCommitSha=String(b.source_git_commit_sha||"").toLowerCase();
    if(b.schema!=="xgmind-public-match-xg-v1"||! /^[0-9a-f]{64}$/.test(snapshotSha)||
      !/^[0-9a-f]{40}$/.test(gitBlobSha)||!/^[0-9a-f]{40}$/.test(gitCommitSha)||
      b.license!==LICENSE||b.attribution!==ATTRIBUTION||!Array.isArray(b.matches)||b.matches.length<1||b.matches.length>500)
      return reply(400,{error:"INVALID_SCHEMA_OR_SOURCE_HASH"});

    const leagues=new Set(["Premier League","La Liga","Serie A","Bundesliga","Ligue 1"]);
    const baseRows=[];
    for(const m of b.matches){
      if(!leagues.has(m.league)||!m.match_id||! /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(m.match_date)||!m.home_team||!m.away_team||
        (m.xg_home!==null&&(typeof m.xg_home!=="number"||!Number.isFinite(m.xg_home)||m.xg_home<0))||
        (m.xg_away!==null&&(typeof m.xg_away!=="number"||!Number.isFinite(m.xg_away)||m.xg_away<0))||
        (m.home_score!==null&&!Number.isInteger(m.home_score))||(m.away_score!==null&&!Number.isInteger(m.away_score)))
        return reply(422,{error:"ROW_VALIDATION_FAILED",match_id:String(m.match_id||"")});
      baseRows.push({
        provider:PROVIDER,provider_match_id:String(m.match_id),match_date:m.match_date,
        season_year:m.season_year,league_code:m.league_code,league:m.league,country:m.country,round:m.round,
        home_team:m.home_team,away_team:m.away_team,home_score:m.home_score,away_score:m.away_score,
        half_home_score:m.half_home_score,half_away_score:m.half_away_score,home_xg:m.xg_home,away_xg:m.xg_away,
        shots_total_home:m.shots_total_home,shots_total_away:m.shots_total_away,
        shots_on_target_home:m.shots_on_target_home,shots_on_target_away:m.shots_on_target_away,
        corners_home:m.corners_home,corners_away:m.corners_away,possession_home:m.possession_home,
        possession_away:m.possession_away,result:m.result,source_url:"https://xgmind.com",
        source_snapshot_sha256:snapshotSha,license:LICENSE,attribution:ATTRIBUTION
      });
    }

    const url=Deno.env.get("SUPABASE_URL"),key=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    if(!url||!key) return reply(500,{error:"SERVER_CREDENTIALS_MISSING"});
    const headers={apikey:key,authorization:"Bearer "+key};
    const manifestQuery=url+"/rest/v1/xgmind_public_archive_source_snapshot_manifest?provider=eq."+PROVIDER+
      "&source_snapshot_sha256=eq."+snapshotSha+"&select=source_git_blob_sha,source_git_commit_sha,source_updated_at,source_url";
    const manifestRead=await fetch(manifestQuery,{headers});
    if(!manifestRead.ok) return reply(502,{error:"SOURCE_MANIFEST_READ_FAILED",detail:(await manifestRead.text()).slice(0,500)});
    let manifestRows=await manifestRead.json();

    if(manifestRows.length>0&&manifestRows[0].source_git_blob_sha!==gitBlobSha)
      return reply(409,{error:"SOURCE_SNAPSHOT_BLOB_CONFLICT",snapshot_sha256:snapshotSha});

    if(manifestRows.length===0){
      const sourceUpdatedAt=await sourceCommitDate(gitCommitSha);
      const sourceUrl="https://github.com/"+SOURCE_REPO+"/blob/"+gitCommitSha+"/"+SOURCE_PATH;
      const manifestInsert=await fetch(url+"/rest/v1/xgmind_public_archive_source_snapshot_manifest",{
        method:"POST",
        headers:{...headers,"content-type":"application/json","prefer":"resolution=ignore-duplicates,return=minimal"},
        body:JSON.stringify([{
          provider:PROVIDER,source_snapshot_sha256:snapshotSha,source_git_blob_sha:gitBlobSha,
          source_git_commit_sha:gitCommitSha,source_updated_at:sourceUpdatedAt,source_url:sourceUrl,
          license:LICENSE,attribution:ATTRIBUTION
        }])
      });
      if(!manifestInsert.ok) return reply(502,{error:"SOURCE_MANIFEST_INSERT_FAILED",detail:(await manifestInsert.text()).slice(0,500)});
      const verify=await fetch(manifestQuery,{headers});
      if(!verify.ok) return reply(502,{error:"SOURCE_MANIFEST_VERIFY_FAILED",detail:(await verify.text()).slice(0,500)});
      manifestRows=await verify.json();
      if(manifestRows.length!==1||manifestRows[0].source_git_blob_sha!==gitBlobSha)
        return reply(409,{error:"SOURCE_MANIFEST_CONFLICT",snapshot_sha256:snapshotSha});
    }

    const canonicalCommitSha=String(manifestRows[0].source_git_commit_sha);
    const canonicalSourceUpdatedAt=String(manifestRows[0].source_updated_at);
    const rows=baseRows.map(row=>({
      ...row,source_git_blob_sha:gitBlobSha,source_git_commit_sha:canonicalCommitSha,
      source_updated_at:canonicalSourceUpdatedAt
    }));
    const snapshotRows=rows.map(({source_git_blob_sha:_blob,source_git_commit_sha:_commit,...row})=>row);

    const snapshotRes=await fetch(url+"/rest/v1/xgmind_public_archive_match_xg_snapshots?on_conflict=provider_match_id,source_snapshot_sha256",{
      method:"POST",headers:{...headers,"content-type":"application/json","prefer":"resolution=ignore-duplicates,return=representation"},
      body:JSON.stringify(snapshotRows)
    });
    if(!snapshotRes.ok) return reply(502,{error:"SNAPSHOT_INSERT_FAILED",detail:(await snapshotRes.text()).slice(0,500)});
    const snapshotInserted=await snapshotRes.json();

    const mainRes=await fetch(url+"/rest/v1/xgmind_public_archive_match_xg?on_conflict=provider,provider_match_id",{
      method:"POST",headers:{...headers,"content-type":"application/json","prefer":"resolution=merge-duplicates,return=minimal"},
      body:JSON.stringify(rows)
    });
    if(!mainRes.ok) return reply(502,{error:"UPSERT_FAILED",detail:(await mainRes.text()).slice(0,500)});

    return reply(200,{
      status:"completed",upserted:rows.length,snapshot_rows_inserted:Array.isArray(snapshotInserted)?snapshotInserted.length:0,
      source_snapshot_sha256:snapshotSha,source_git_blob_sha:gitBlobSha,source_git_commit_sha:canonicalCommitSha,
      source_updated_at:canonicalSourceUpdatedAt,source_manifest_verified:true,
      provider:PROVIDER,license:LICENSE,attribution:ATTRIBUTION
    });
  }catch(e){
    return reply(401,{error:"OIDC_OR_REQUEST_VALIDATION_FAILED",detail:String(e).slice(0,300)});
  }
});
