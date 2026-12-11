import unittest
from datetime import datetime,timezone
from tipsaudit_odds_collector import audit

class TipsAuditCollectorTests(unittest.TestCase):
 def test_only_pre_kickoff_non_reversed_rows_are_eligible(self):
  payload={"generated_at":"2026-12-11T05:40:11+00:00","count":3,"predictions":[
   {"id":1,"logged_at_utc":"2026-12-10T10:00:00+00:00","kickoff_utc":"2026-12-11T10:00:00+00:00","league":"Premier League","home":"A","away":"B","logged_before_kickoff":1,"prediction_odds_taken":2.1,"prediction_closing_odds":2.0,"pin_filled_at_utc":None,"teams_reversed_after_logging":0,"hash":"a"},
   {"id":2,"logged_at_utc":"2026-12-11T11:00:00+00:00","kickoff_utc":"2026-12-11T10:00:00+00:00","league":"La Liga","home":"C","away":"D","logged_before_kickoff":0,"prediction_odds_taken":None,"prediction_closing_odds":None,"pin_filled_at_utc":None,"teams_reversed_after_logging":0,"hash":"b"},
   {"id":3,"logged_at_utc":"2026-12-10T10:00:00+00:00","kickoff_utc":"2026-12-11T10:00:00+00:00","league":"Serie A","home":"E","away":"F","logged_before_kickoff":1,"prediction_odds_taken":2.4,"prediction_closing_odds":2.3,"pin_filled_at_utc":None,"teams_reversed_after_logging":1,"hash":"c"}]}
  r=audit(payload,datetime(2026,12,11,tzinfo=timezone.utc))
  self.assertEqual(r["counts"]["five_league_rows"],3)
  self.assertEqual(r["counts"]["pre_kickoff_non_reversed_nonvoid"],1)
 def test_missing_prices_remain_missing(self):
  p={"generated_at":"x","count":1,"predictions":[{"id":1,"logged_at_utc":"2026-12-10T10:00:00+00:00","kickoff_utc":"2026-12-11T10:00:00+00:00","league":"Ligue 1","home":"A","away":"B","logged_before_kickoff":1,"prediction_odds_taken":None,"prediction_closing_odds":None,"pin_filled_at_utc":None,"teams_reversed_after_logging":0,"hash":"x"}]}
  r=audit(p,datetime(2026,12,11,tzinfo=timezone.utc))
  self.assertEqual(r["counts"]["missing_taken_price"],1)
  self.assertEqual(r["matches"][0]["prediction_odds_taken"],None)
if __name__=="__main__": unittest.main()
