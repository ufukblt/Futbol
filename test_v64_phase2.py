import hashlib,tempfile,unittest,json
from email.message import Message
from urllib.error import HTTPError
from unittest.mock import patch
from pathlib import Path
from v64_provider_adapters import SnapshotStore,ProviderError,parse_aware,StrikerAPIAdapter,PitchAPIAdapter,JsonHttpClient
from lineup_data_pipeline import normalize_lineup_record,player_minutes_summary
from injury_suspension_registry import normalize_absence
from odds_snapshot_pipeline import normalize_odds_row,normalize_oddsrelay_change,normalize_oddsrelay_closing_outcome,derive_observed_window,no_vig_1x2
from source_quality_report import build_quality_report
from xg_provider_adapters import normalize_pitchapi_shot
K="2026-12-14T18:00:00Z"
class TestV64Phase2(unittest.TestCase):
 def test_snapshot_hash_and_source_identity(self):
  with tempfile.TemporaryDirectory() as d:
   s=SnapshotStore(d).save("strikerapi","e1",{"xg":.7},"2026-12-14T17:00:00Z",K,"2026-12-14T17:01:00Z",True,storage_permission_basis="test://retention-approved")
   self.assertEqual(s.source_record_id,"e1");self.assertTrue(s.pre_kickoff_verified)
   self.assertEqual(s.sha256,hashlib.sha256(Path(s.path).read_bytes()).hexdigest())
   manifest=json.loads(Path(s.manifest_path).read_text())
   self.assertEqual(manifest["source_record_id"],"e1")
   self.assertEqual(manifest["sha256"],s.sha256)
   self.assertTrue(manifest["pre_kickoff_verified"])
 def test_storage_permission_fail_closed(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ProviderError):SnapshotStore(d).save("x","i",{},None,K,storage_allowed=False)
 def test_naive_time_unknown(self): self.assertIsNone(parse_aware("2026-12-14T17:00:00"))
 def test_lineup_roles_separate(self):
  b={"published_at":"2026-12-14T16:00:00Z","collected_at":"2026-12-14T16:01:00Z","source_id":"club-official","source_url":"https://club.example/team-sheet"}
  a=normalize_lineup_record({**b,"lineup_role":"confirmed_starting_xi"},K)
  p=normalize_lineup_record({**b,"lineup_role":"probable_starting_xi"},K)
  self.assertNotEqual(a["lineup_role"],p["lineup_role"])
 def test_missing_lineup_time_unknown(self): self.assertEqual(normalize_lineup_record({"lineup_role":"confirmed_starting_xi"},K)["status"],"UNKNOWN")
 def test_absence_not_injury(self):
  x=normalize_absence({"status":"absent_from_squad","source_url":"https://club.example","published_at":"2026-12-14T16:00:00Z","collected_at":"2026-12-14T16:01:00Z"},K)
  self.assertEqual(x["model_status"],"ABSENT_REASON_UNKNOWN")
 def test_last5_needs_five_prior_matches(self):
  rows=[{"kickoff_at":f"2026-12-{d:02d}T12:00:00Z","minutes":90} for d in range(1,5)]
  self.assertIsNone(player_minutes_summary(rows,K)["last5_minutes"])
 def test_postkickoff_odds_rejected(self):
  r=normalize_odds_row({"observed_at":"2026-12-14T18:01:00Z","collected_at":"2026-12-14T18:02:00Z","decimal_odds":2.1,"bookmaker":"B","market":"1x2","outcome":"1"},K)
  self.assertFalse(r["model_eligible"])
 def test_missing_odds_capture_time_unknown(self):
  r=normalize_odds_row({"observed_at":"2026-12-14T17:00:00Z","decimal_odds":2.1,"bookmaker":"B","market":"1x2","outcome":"1"},K)
  self.assertFalse(r["model_eligible"])
 def test_single_snapshot_no_movement(self):
  r=derive_observed_window([{"model_eligible":True,"observed_at":"2026-12-14T16:00:00Z","decimal_odds":2.0}])
  self.assertEqual(r["status"],"SINGLE_SNAPSHOT_NO_MOVEMENT");self.assertIsNone(r["true_opening_price"])
 def test_two_snapshots_observed_only(self):
  rows=[{"model_eligible":True,"observed_at":"2026-12-14T15:00:00Z","decimal_odds":2.0},{"model_eligible":True,"observed_at":"2026-12-14T17:00:00Z","decimal_odds":1.8}]
  r=derive_observed_window(rows);self.assertAlmostEqual(r["observed_change_pct"],-10);self.assertIsNone(r["true_closing_price"])
 def test_no_vig_complete_market_only(self):
  self.assertIsNone(no_vig_1x2([{"model_eligible":True,"market":"1x2","outcome":"1","decimal_odds":2.0}]))
  p=no_vig_1x2([{"fixture_id":"m","bookmaker":"A","source_id":"oddsrelay","model_eligible":True,"market":"1x2","outcome":"1","decimal_odds":2,"observed_at":"2026-12-14T17:00:00Z"},{"fixture_id":"m","bookmaker":"A","source_id":"oddsrelay","model_eligible":True,"market":"1x2","outcome":"X","decimal_odds":3,"observed_at":"2026-12-14T17:00:00Z"},{"fixture_id":"m","bookmaker":"A","source_id":"oddsrelay","model_eligible":True,"market":"1x2","outcome":"2","decimal_odds":4,"observed_at":"2026-12-14T17:00:00Z"}])
  self.assertAlmostEqual(sum(p.values()),1)
 def test_unknown_denominator_is_null(self):
  r=build_quality_report([],[{"league":"PL","source_id":"x","field":"xg","fixture_id":"m","status":"UNKNOWN"}])
  self.assertIsNone(r["groups"][0]["coverage_pct"])
  self.assertEqual(r["groups"][0]["status"],"UNKNOWN_DENOMINATOR")
 def test_pre_kickoff_rows_count_as_verified_coverage(self):
  r=build_quality_report([{"league":"PL","fixture_id":"m"}],[{"league":"PL","source_id":"x","field":"xg","fixture_id":"m","source_record_id":"r","status":"VERIFIED_PRE_KICKOFF","value":0.0}])
  self.assertEqual(r["groups"][0]["verified_fixture_count"],1);self.assertEqual(r["groups"][0]["coverage_pct"],100.0)
  self.assertEqual(r["groups"][0]["pre_kickoff_verified_fixture_count"],1);self.assertEqual(r["groups"][0]["pre_kickoff_coverage_pct"],100.0)


# CI recheck after syncing the latest Phase 1 baseline.

 def test_snapshot_rejects_event_after_capture(self):
  with tempfile.TemporaryDirectory() as d:
   s=SnapshotStore(d).save("x","i",{},"2026-12-14T17:02:00Z",K,"2026-12-14T17:01:00Z",True,storage_permission_basis="test://retention-approved")
   self.assertFalse(s.pre_kickoff_verified);self.assertEqual(s.status,"UNKNOWN")
 def test_snapshot_rejects_capture_at_kickoff(self):
  with tempfile.TemporaryDirectory() as d:
   s=SnapshotStore(d).save("x","i",{},"2026-12-14T17:00:00Z",K,K,True,storage_permission_basis="test://retention-approved")
   self.assertFalse(s.pre_kickoff_verified)
 def test_lineup_rejects_publish_after_capture(self):
  x=normalize_lineup_record({"published_at":"2026-12-14T16:02:00Z","collected_at":"2026-12-14T16:01:00Z","lineup_role":"confirmed_starting_xi"},K)
  self.assertEqual(x["status"],"UNKNOWN")
 def test_bool_is_not_probability_or_minutes(self):
  x=normalize_lineup_record({"published_at":"2026-12-14T16:00:00Z","collected_at":"2026-12-14T16:01:00Z","lineup_role":"probable_starting_xi","play_probability":True},K)
  self.assertIsNone(x["play_probability"])
  self.assertEqual(player_minutes_summary([{"kickoff_at":"2026-12-13T12:00:00Z","minutes":True}],K)["matches_available"],0)
 def test_boolean_odds_rejected(self):
  r=normalize_odds_row({"observed_at":"2026-12-14T17:00:00Z","collected_at":"2026-12-14T17:01:00Z","decimal_odds":True,"bookmaker":"B","market":"1x2","outcome":"1"},K)
  self.assertFalse(r["model_eligible"])
 def test_no_vig_refuses_mixed_bookmakers(self):
  rows=[{"fixture_id":"m","bookmaker":"A","source_id":"oddsrelay","model_eligible":True,"market":"1x2","outcome":"1","decimal_odds":2,"observed_at":"2026-12-14T17:00:00Z"},{"fixture_id":"m","bookmaker":"B","source_id":"oddsrelay","model_eligible":True,"market":"1x2","outcome":"X","decimal_odds":3,"observed_at":"2026-12-14T17:00:00Z"},{"fixture_id":"m","bookmaker":"A","source_id":"oddsrelay","model_eligible":True,"market":"1x2","outcome":"2","decimal_odds":4,"observed_at":"2026-12-14T17:00:00Z"}]
  self.assertIsNone(no_vig_1x2(rows))
 def test_no_vig_refuses_duplicate_outcome(self):
  rows=[{"fixture_id":"m","bookmaker":"A","source_id":"oddsrelay","model_eligible":True,"market":"1x2","outcome":"1","decimal_odds":2,"observed_at":"2026-12-14T17:00:00Z"},{"fixture_id":"m","bookmaker":"A","source_id":"oddsrelay","model_eligible":True,"market":"1x2","outcome":"1","decimal_odds":2.1,"observed_at":"2026-12-14T17:00:00Z"},{"fixture_id":"m","bookmaker":"A","source_id":"oddsrelay","model_eligible":True,"market":"1x2","outcome":"X","decimal_odds":3,"observed_at":"2026-12-14T17:00:00Z"},{"fixture_id":"m","bookmaker":"A","source_id":"oddsrelay","model_eligible":True,"market":"1x2","outcome":"2","decimal_odds":4,"observed_at":"2026-12-14T17:00:00Z"}]
  self.assertIsNone(no_vig_1x2(rows))
 def test_no_vig_requires_fixture_and_bookmaker(self):
  rows=[{"model_eligible":True,"market":"1x2","outcome":"1","decimal_odds":2,"observed_at":"2026-12-14T17:00:00Z"},{"model_eligible":True,"market":"1x2","outcome":"X","decimal_odds":3,"observed_at":"2026-12-14T17:00:00Z"},{"model_eligible":True,"market":"1x2","outcome":"2","decimal_odds":4,"observed_at":"2026-12-14T17:00:00Z"}]
  self.assertIsNone(no_vig_1x2(rows))



 def test_pitchapi_shot_mapper_preserves_penalty_and_missing_xgot(self):
  x=normalize_pitchapi_shot({"id":"s_123abc","team_id":"t_home","player":{"id":"p_123abc"},"expected_goals":0.76,"situation":"Penalty"}, "match-1","PL","2026/27",K,"2026-12-13T18:30:00Z","2026-12-13T19:00:00Z")
  self.assertEqual(x["source_record_id"],"s_123abc")
  self.assertTrue(x["penalty_flag"])
  self.assertEqual(x["penalty_xg"],0.76)
  self.assertIsNone(x["npxg"])
  self.assertIsNone(x["xgot"])
  self.assertTrue(x["model_eligible"])
 def test_oddsrelay_change_mapper_uses_provider_timestamp(self):
  x=normalize_oddsrelay_change({"event_id":"evt-1","timestamp":"2026-12-14T17:00:00Z","bookmaker":"Book A","market":"h2h","outcome":"1","price":2.1},K,"2026-12-14T17:01:00Z","fixture-1",history_gaps=[])
  self.assertTrue(x["model_eligible"])
  self.assertEqual(x["provider_event_id"],"evt-1")
  self.assertIsNone(x["source_record_id"])
 def test_oddsrelay_exchange_without_bookmaker_price_is_not_decimal_odds(self):
  x=normalize_oddsrelay_change({"event_id":"evt-1","timestamp":"2026-12-14T17:00:00Z","bookmaker":"Exchange A","market":"h2h","outcome":"1","back_price":2.1,"lay_price":2.2},K,"2026-12-14T17:01:00Z","fixture-1")
  self.assertFalse(x["model_eligible"])

 def test_oddsrelay_team_name_outcomes_map_only_with_explicit_fixture_teams(self):
  home=normalize_oddsrelay_change({"event_id":"evt-1","timestamp":"2026-12-14T17:00:00Z","bookmaker":"Book A","market":"h2h","outcome":"Home FC","price":2.0},K,"2026-12-14T17:01:00Z","fixture-1","Home FC","Away FC")
  away=normalize_oddsrelay_change({"event_id":"evt-1","timestamp":"2026-12-14T17:00:00Z","bookmaker":"Book A","market":"h2h","outcome":"Away FC","price":4.0},K,"2026-12-14T17:01:00Z","fixture-1","Home FC","Away FC")
  self.assertEqual(home["outcome"],"1");self.assertEqual(away["outcome"],"2")

 def test_lineup_without_source_url_is_not_eligible(self):
  x=normalize_lineup_record({"published_at":"2026-12-14T16:00:00Z","collected_at":"2026-12-14T16:01:00Z","lineup_role":"confirmed_starting_xi","source_id":"feed"},K)
  self.assertEqual(x["status"],"UNKNOWN")
 def test_odds_without_provider_identity_is_not_eligible(self):
  x=normalize_odds_row({"observed_at":"2026-12-14T17:00:00Z","collected_at":"2026-12-14T17:01:00Z","decimal_odds":2.1,"bookmaker":"Book A","market":"1x2","outcome":"1"},K)
  self.assertFalse(x["model_eligible"])



 def test_no_vig_refuses_mixed_observation_timestamps(self):
  rows=[{"fixture_id":"m","bookmaker":"A","source_id":"oddsrelay","model_eligible":True,"market":"1x2","outcome":"1","decimal_odds":2,"observed_at":"2026-12-14T17:00:00Z"},{"fixture_id":"m","bookmaker":"A","source_id":"oddsrelay","model_eligible":True,"market":"1x2","outcome":"X","decimal_odds":3,"observed_at":"2026-12-14T17:01:00Z"},{"fixture_id":"m","bookmaker":"A","source_id":"oddsrelay","model_eligible":True,"market":"1x2","outcome":"2","decimal_odds":4,"observed_at":"2026-12-14T17:00:00Z"}]
  self.assertIsNone(no_vig_1x2(rows))



 def test_verified_but_empty_value_does_not_count_coverage(self):
  r=build_quality_report([{"league":"PL","fixture_id":"m"}],[{"league":"PL","source_id":"x","field":"xg","fixture_id":"m","source_record_id":"r","status":"VERIFIED_PRE_KICKOFF","value":None}])
  self.assertEqual(r["groups"][0]["verified_fixture_count"],0)
  self.assertEqual(r["groups"][0]["coverage_pct"],0.0)
  self.assertEqual(r["groups"][0]["unknown_count"],1)
 def test_out_of_scope_fixture_does_not_inflate_coverage(self):
  r=build_quality_report([{"league":"PL","fixture_id":"m1"}],[{"league":"PL","source_id":"x","field":"xg","fixture_id":"orphan","source_record_id":"r","status":"VERIFIED_PRE_KICKOFF","value":0.4}])
  self.assertEqual(r["groups"][0]["verified_fixture_count"],0)
  self.assertEqual(r["groups"][0]["coverage_pct"],0.0)

 def test_verified_postkickoff_data_is_not_pre_kickoff_coverage(self):
  r=build_quality_report([{"league":"PL","fixture_id":"m"}],[{"league":"PL","source_id":"x","field":"xg","fixture_id":"m","source_record_id":"r","status":"VERIFIED","value":0.7,"collected_at":"2026-12-14T17:00:00Z"}])
  self.assertEqual(r["groups"][0]["coverage_pct"],100.0)
  self.assertEqual(r["groups"][0]["pre_kickoff_coverage_pct"],0.0)
 def test_quality_freshness_uses_collection_time(self):
  r=build_quality_report([{"league":"PL","fixture_id":"m"}],[{"league":"PL","source_id":"x","field":"xg","fixture_id":"m","source_record_id":"r","status":"VERIFIED_PRE_KICKOFF","value":0.4,"event_time":"2026-12-01T17:00:00Z","collected_at":"2026-12-14T17:00:00Z"}])
  self.assertEqual(r["groups"][0]["latest_collected_at"],"2026-12-14T17:00:00Z")



 def test_confirmed_injury_requires_source_identity(self):
  row={"status":"confirmed_injured","source_url":"https://club.example/injuries","published_at":"2026-12-14T16:00:00Z","collected_at":"2026-12-14T16:01:00Z"}
  self.assertEqual(normalize_absence(row,K)["model_status"],"UNKNOWN")
  row["source_id"]="club-official"
  self.assertEqual(normalize_absence(row,K)["model_status"],"CONFIRMED_INJURED")



 def test_lineup_event_time_is_not_a_publication_timestamp(self):
  x=normalize_lineup_record({"event_time":"2026-12-14T16:00:00Z","collected_at":"2026-12-14T16:01:00Z","lineup_role":"confirmed_starting_xi","source_id":"club","source_url":"https://club.example"},K)
  self.assertEqual(x["status"],"UNKNOWN")
 def test_injury_event_time_is_not_a_publication_timestamp(self):
  x=normalize_absence({"status":"confirmed_injured","event_time":"2026-12-14T16:00:00Z","collected_at":"2026-12-14T16:01:00Z","source_id":"club","source_url":"https://club.example"},K)
  self.assertEqual(x["model_status"],"UNKNOWN")



 def test_nan_and_null_strings_do_not_count_as_values(self):
  rows=[{"league":"PL","source_id":"x","field":"xg","fixture_id":"m1","source_record_id":"r1","status":"VERIFIED_PRE_KICKOFF","value":float("nan")},{"league":"PL","source_id":"x","field":"xg","fixture_id":"m2","source_record_id":"r2","status":"VERIFIED_PRE_KICKOFF","value":"null"}]
  r=build_quality_report([{"league":"PL","fixture_id":"m1"},{"league":"PL","fixture_id":"m2"}],rows)
  self.assertEqual(r["groups"][0]["verified_fixture_count"],0)
  self.assertEqual(r["groups"][0]["unknown_count"],2)



 def test_odds_event_time_after_capture_is_rejected(self):
  r=normalize_odds_row({"observed_at":"2026-12-14T17:00:00Z","event_time":"2026-12-14T17:02:00Z","collected_at":"2026-12-14T17:01:00Z","decimal_odds":2.1,"source_id":"book-feed","provider_event_id":"e1","bookmaker":"Book A","market":"1x2","outcome":"1"},K)
  self.assertFalse(r["model_eligible"])



 def test_provider_rate_pacing_respects_conservative_limits(self):
  self.assertEqual(StrikerAPIAdapter().client.limiter.interval,6.0)
  self.assertEqual(PitchAPIAdapter().client.limiter.interval,1.0)



 def test_json_http_client_sets_content_type_for_post(self):
  class Response:
   status=200
   headers={}
   def __enter__(self): return self
   def __exit__(self,*args): return False
   def read(self): return b'{"ok":true}'
  seen={}
  def opener(req,timeout):
   seen["content_type"]=req.get_header("Content-type")
   return Response()
  client=JsonHttpClient(retries=0,interval=0,opener=opener)
  payload,status,_=client.request("https://api.example/tool",method="POST",body={"a":1})
  self.assertEqual(seen["content_type"],"application/json")
  self.assertTrue(payload["ok"]);self.assertEqual(status,200)
 def test_json_http_client_retries_429_using_retry_after(self):
  class Response:
   status=200
   headers={}
   def __enter__(self): return self
   def __exit__(self,*args): return False
   def read(self): return b'{"ok":true}'
  calls={"n":0}
  def opener(req,timeout):
   calls["n"]+=1
   if calls["n"]==1:
    headers=Message();headers["Retry-After"]="0"
    raise HTTPError(req.full_url,429,"rate limited",headers,None)
   return Response()
  client=JsonHttpClient(retries=1,interval=0,opener=opener)
  with patch("v64_provider_adapters.time.sleep") as sleep:
   payload,status,_=client.request("https://api.example/tool")
  self.assertEqual(calls["n"],2);self.assertEqual(status,200);self.assertTrue(payload["ok"])
  sleep.assert_called_once_with(0.0)
 def test_strikerapi_rejects_unsafe_tool_name(self):
  with self.assertRaises(ProviderError): StrikerAPIAdapter().call_tool("../get_standings",{})



 def test_no_vig_refuses_mixed_providers(self):
  rows=[{"fixture_id":"m","bookmaker":"A","source_id":"oddsrelay","model_eligible":True,"market":"1x2","outcome":"1","decimal_odds":2,"observed_at":"2026-12-14T17:00:00Z"},{"fixture_id":"m","bookmaker":"A","source_id":"strikerapi","model_eligible":True,"market":"1x2","outcome":"X","decimal_odds":3,"observed_at":"2026-12-14T17:00:00Z"},{"fixture_id":"m","bookmaker":"A","source_id":"oddsrelay","model_eligible":True,"market":"1x2","outcome":"2","decimal_odds":4,"observed_at":"2026-12-14T17:00:00Z"}]
  self.assertIsNone(no_vig_1x2(rows))



 def test_snapshot_manifest_preserves_unknown_chronology(self):
  with tempfile.TemporaryDirectory() as d:
   s=SnapshotStore(d).save("x",None,{"xg":None},None,K,"2026-12-14T17:01:00Z",True,storage_permission_basis="test://retention-approved")
   m=json.loads(Path(s.manifest_path).read_text())
   self.assertEqual(m["status"],"UNKNOWN")
   self.assertIsNone(m["source_record_id"])
   self.assertIsNone(m["event_time"])



 def test_snapshot_manifest_verification_detects_tampering(self):
  with tempfile.TemporaryDirectory() as d:
   store=SnapshotStore(d)
   s=store.save("x","id",{"xg":0.4},"2026-12-14T17:00:00Z",K,"2026-12-14T17:01:00Z",True,storage_permission_basis="test://retention-approved")
   self.assertTrue(store.verify(s))
   Path(s.path).write_bytes(b'{"xg":0.9}')
   self.assertFalse(store.verify(s))



 def test_snapshot_manifest_permission_tampering_is_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   store=SnapshotStore(d)
   s=store.save("x","id",{"xg":0.4},"2026-12-14T17:00:00Z",K,"2026-12-14T17:01:00Z",True,storage_permission_basis="test://retention-approved")
   manifest=json.loads(Path(s.manifest_path).read_text())
   manifest["storage_permission_approved"]=False
   Path(s.manifest_path).write_text(json.dumps(manifest))
   self.assertFalse(store.verify(s))



 def test_oddsrelay_history_with_gaps_is_not_model_eligible(self):
  x=normalize_oddsrelay_change({"event_id":"evt-1","timestamp":"2026-12-14T17:00:00Z","bookmaker":"Book A","market":"h2h","outcome":"1","price":2.1},K,"2026-12-14T17:01:00Z","fixture-1",history_gaps=[{"timestamp":"2026-12-14T16:30:00Z","why":"source interruption"}])
  self.assertFalse(x["model_eligible"])
  self.assertEqual(x["history_status"],"GAPS_PRESENT")
 def test_oddsrelay_history_without_gap_metadata_is_unknown(self):
  x=normalize_oddsrelay_change({"event_id":"evt-1","timestamp":"2026-12-14T17:00:00Z","bookmaker":"Book A","market":"h2h","outcome":"1","price":2.1},K,"2026-12-14T17:01:00Z","fixture-1")
  self.assertFalse(x["model_eligible"])
  self.assertEqual(x["history_status"],"GAP_STATUS_UNKNOWN")



 def test_oddsrelay_day_open_is_not_market_inception(self):
  x=normalize_oddsrelay_closing_outcome({"event_id":"evt-1","bookmaker":"Book A","market":"h2h","name":"1","open_at":"2026-12-14T00:00:00Z","open_price":2.4,"close_at":"2026-12-14T17:59:00Z","close_price":2.0},K,"2026-12-14T17:59:30Z","fixture-1")
  self.assertEqual(x["provider_window_open_price"],2.4)
  self.assertEqual(x["opening_semantics"],"FIRST_SEEN_IN_UTC_DAY_WINDOW")
  self.assertNotIn("true_opening_price",x)
 def test_oddsrelay_close_captured_after_kickoff_is_audit_only(self):
  x=normalize_oddsrelay_closing_outcome({"event_id":"evt-1","bookmaker":"Book A","market":"h2h","name":"1","open_at":"2026-12-14T00:00:00Z","open_price":2.4,"close_at":"2026-12-14T17:59:00Z","close_price":2.0},K,"2026-12-14T18:10:00Z","fixture-1")
  self.assertFalse(x["model_eligible"]);self.assertTrue(x["audit_only"])
 def test_oddsrelay_close_captured_before_kickoff_can_be_eligible(self):
  x=normalize_oddsrelay_closing_outcome({"event_id":"evt-1","bookmaker":"Book A","market":"h2h","name":"1","open_at":"2026-12-14T00:00:00Z","open_price":2.4,"close_at":"2026-12-14T17:59:00Z","close_price":2.0},K,"2026-12-14T17:59:30Z","fixture-1")
  self.assertTrue(x["model_eligible"]);self.assertFalse(x["audit_only"])



 def test_snapshot_storage_requires_permission_reference(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ProviderError):
    SnapshotStore(d).save("x","id",{"xg":0.4},"2026-12-14T17:00:00Z",K,"2026-12-14T17:01:00Z",True)

if __name__ == "__main__":
 unittest.main()
