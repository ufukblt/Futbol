import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createRemoteJWKSet, jwtVerify } from "npm:jose@5.9.6";
const JWKS=createRemoteJWKSet(new URL("https://token.actions.githubusercontent.com/.well-known/jwks"));
const REPO="ufukblt/Futbol", REF="refs/heads/main";
const WF="ufukblt/Futbol/.github/workflows/xgmind-public-archive-ingest.yml@refs/heads/main";
const reply=(status:number,body:Record<string,unknown>)=>new Response(JSON.stringify(body),{status,headers:{"content-type":"application/json","cache-control":"no-store"}});
Deno.serve(async(req:Request)=>{
 if(req.method!=="POST") return reply(405,{error:"POST_REQUIRED"});
 const auth=req.headers.get("authorization")||"", token=auth.startsWith("Bearer ")?auth.slice(7):"";
 if(!token) return reply(401,{error:"OIDC_REQUIRED"});
 try{
  const {payload:c}=await jwtVerify(token,JWKS,{issuer:"https://token.actions.githubusercontent.com",audience:"supabase-xgmind-archive-ingest"});
  if(c.repository!==REPO||c.ref!==REF||c.workflow_ref!==WF) return reply(403,{error:"WORKFLOW_NOT_AUTHORIZED"});
  const raw=await req.text(); if(raw.length>4_000_000) return reply(413,{error:"PAYLOAD_TOO_LARGE"});
  const b=JSON.parse(raw);
  if(b.schema!=="xgmind-public-match-xg-v1"||! /^[0-9a-f]{64}$/.test(String(b.snapshot_sha256||""))||
   !/^[0-9a-f]{40}$/.test(String(b.source_git_blob_sha||""))||!/^[0-9a-f]{40}$/.test(String(b.source_git_commit_sha||""))||
   b.license!=="CC-BY-4.0"||b.attribution!=="XG Mind"||!Array.isArray(b.matches)||b.matches.length<1||b.matches.length>500)
    return reply(400,{error:"INVALID_SCHEMA_OR_SOURCE_HASH"});
  const leagues=new Set(["Premier League","La Liga","Serie A","Bundesliga","Ligue 1"]);
  const rows=[];
  for(const m of b.matches){
   if(!leagues.has(m.league)||!m.match_id||!/^\d{4}-\d{2}-\d{2}$/.test(m.match_date)||!m.home_team||!m.away_team||
    (m.xg_home!==null&&(typeof m.xg_home!=="number"||!Number.isFinite(m.xg_home)||m.xg_home<0))||
    (m.xg_away!==null&&(typeof m.xg_away!=="number"||!Number.isFinite(m.xg_away)||m.xg_away<0))||
    (m.home_score!==null&&!Number.isInteger(m.home_score))||(m.away_score!==null&&!Number.isInteger(m.away_score)))
      return reply(422,{error:"ROW_VALIDATION_FAILED",match_id:String(m.match_id||"")});
   rows.push({provider:"xgmind_public_archive",provider_match_id:String(m.match_id),match_date:m.match_date,
    season_year:m.season_year,league_code:m.league_code,league:m.league,country:m.country,round:m.round,
    home_team:m.home_team,away_team:m.away_team,home_score:m.home_score,away_score:m.away_score,
    half_home_score:m.half_home_score,half_away_score:m.half_away_score,home_xg:m.xg_home,away_xg:m.xg_away,
    shots_total_home:m.shots_total_home,shots_total_away:m.shots_total_away,
    shots_on_target_home:m.shots_on_target_home,shots_on_target_away:m.shots_on_target_away,
    corners_home:m.corners_home,corners_away:m.corners_away,possession_home:m.possession_home,
    possession_away:m.possession_away,result:m.result,source_url:"https://xgmind.com",
    source_snapshot_sha256:b.snapshot_sha256,source_updated_at:b.source_updated_at,
    license:"CC-BY-4.0",attribution:"XG Mind"});
  }
  const url=Deno.env.get("SUPABASE_URL"),key=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
  if(!url||!key) return reply(500,{error:"SERVER_CREDENTIALS_MISSING"});
  const snapshotRes=await fetch(url+"/rest/v1/xgmind_public_archive_match_xg_snapshots?on_conflict=provider_match_id,source_snapshot_sha256",{method:"POST",
   headers:{apikey:key,authorization:"Bearer "+key,"content-type":"application/json",prefer:"resolution=ignore-duplicates,return=representation"},body:JSON.stringify(rows)});
  if(!snapshotRes.ok) return reply(502,{error:"SNAPSHOT_INSERT_FAILED",detail:(await snapshotRes.text()).slice(0,500)});
  const snapshotRows=await snapshotRes.json();
  const r=await fetch(url+"/rest/v1/xgmind_public_archive_match_xg?on_conflict=provider,provider_match_id",{method:"POST",
   headers:{apikey:key,authorization:"Bearer "+key,"content-type":"application/json",prefer:"resolution=merge-duplicates,return=minimal"},body:JSON.stringify(rows)});
  if(!r.ok) return reply(502,{error:"UPSERT_FAILED",detail:(await r.text()).slice(0,500)});
  // Fill only missing Git blob SHAs for rows in this exact SHA-256 snapshot.
  // Existing rows keep their original blob provenance; no prior hash is overwritten.
  const backfillRes=await fetch(url+"/rest/v1/xgmind_public_archive_match_xg?provider=eq.xgmind_public_archive&source_snapshot_sha256=eq."+b.snapshot_sha256+"&source_git_blob_sha=is.null",{method:"PATCH",
   headers:{apikey:key,authorization:"Bearer "+key,"content-type":"application/json",prefer:"return=representation"},
   body:JSON.stringify({source_git_blob_sha:b.source_git_blob_sha})});
  if(!backfillRes.ok) return reply(502,{error:"GIT_BLOB_SHA_BACKFILL_FAILED",detail:(await backfillRes.text()).slice(0,500)});
  const backfilled=await backfillRes.json();
  return reply(200,{status:"completed",upserted:rows.length,snapshot_rows_inserted:Array.isArray(snapshotRows)?snapshotRows.length:0,
   source_snapshot_sha256:b.snapshot_sha256,source_git_blob_sha:b.source_git_blob_sha,source_git_commit_sha:b.source_git_commit_sha,
   source_git_blob_sha_backfilled:Array.isArray(backfilled)?backfilled.length:0,
   provider:"xgmind_public_archive",license:b.license,attribution:b.attribution});
 }catch(_e){return reply(401,{error:"OIDC_OR_REQUEST_VALIDATION_FAILED"});}
});