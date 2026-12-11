import unittest
from datetime import datetime,timezone,timedelta
from tipsaudit_live_fair_odds_collector import audit

class TipsAuditLiveTests(unittest.TestCase):
 def setUp(self):
  self.now=datetime(2026,12,12,12,tzinfo=timezone.utc)
  self.base={"generated_at":"2026-12-12T11:00:00+00:00","predictions":[
   {"id":1,"league":"Premier League","home":"A","away":"B","kickoff_utc":"2026-12-12T16:00:00+00:00","fair_read_at":"2026-12-12T11:00:00+00:00","fair_probabilities":{"home":0.5,"draw":0.25,"away":0.25},"fair_odds":{"home":2,"draw":4,"away":4},"fair_source":"live","status":"none","value_available":False}]}
 def test_fresh_upcoming_fair_price_is_retained(self):
  r=audit(self.base,self.now)
  self.assertEqual(r["status"],"OK")
  self.assertEqual(r["counts"]["target_league_matches"],1)
  self.assertEqual(r["matches"][0]["market_fair_prob_home"],0.5)
 def test_stale_source_blocks_all_market_values(self):
  p={**self.base,"generated_at":"2026-12-11T23:00:00+00:00"}
  r=audit(p,self.now)
  self.assertEqual(r["status"],"BLOCKED_STALE_SOURCE")
  self.assertEqual(r["matches"],[])
 def test_stale_price_read_is_excluded(self):
  p={**self.base,"predictions":[{**self.base["predictions"][0],"fair_read_at":"2026-12-11T23:00:00+00:00"}]}
  r=audit(p,self.now)
  self.assertEqual(r["status"],"NO_FRESH_TARGET_MATCHES")
  self.assertEqual(r["matches"],[])
if __name__=="__main__": unittest.main()
