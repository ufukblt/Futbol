import unittest
import wyscout_derived_xg as wx

class WyscoutDerivedXgTests(unittest.TestCase):
    def event(self, event_id=1, tags=None, x=90, y=50, event_name="Shot", match_id="m1"):
        return {"id":event_id,"matchId":match_id,"eventName":event_name,
                "positions":[{"x":x,"y":y}],"tags":[{"id":t} for t in (tags or [])]}

    def test_goal_label_and_header_feature_are_extracted(self):
        row = wx.event_to_row(self.event(tags=[101,403]), "England",
                              {("England","m1"):{"league":"Premier League","date":"2018-01-01"}})
        self.assertEqual(row["goal"],1)
        self.assertEqual(row["is_header"],1)
        self.assertGreater(row["angle_rad"],0)
        self.assertGreater(row["distance_m"],0)

    def test_own_goal_is_excluded(self):
        row = wx.event_to_row(self.event(tags=[102]), "England",
                              {("England","m1"):{"league":"Premier League","date":"2018-01-01"}})
        self.assertIsNone(row)

    def test_non_shot_event_is_excluded(self):
        row = wx.event_to_row(self.event(event_name="Pass"), "England",
                              {("England","m1"):{"league":"Premier League","date":"2018-01-01"}})
        self.assertIsNone(row)

    def test_bad_coordinates_are_excluded(self):
        row = wx.event_to_row(self.event(x=101), "England",
                              {("England","m1"):{"league":"Premier League","date":"2018-01-01"}})
        self.assertIsNone(row)

    def test_chronological_holdout_is_disjoint_and_per_league(self):
        rows=[]
        for comp, league in wx.COMPETITIONS.items():
            for i in range(60):
                rows.append({"competition":comp,"league":league,"match_id":f"{comp}-{i}",
                             "match_date":f"2018-{(i//28)+1:02d}-{(i%28)+1:02d}",
                             "goal":i%2,"distance_m":10.0,"angle_rad":0.2,
                             "abs_lateral_m":1.0,"is_header":0})
        train,test,counts=wx.chronological_split(rows,0.2)
        train_ids={(r["competition"],r["match_id"]) for r in train}
        test_ids={(r["competition"],r["match_id"]) for r in test}
        self.assertFalse(train_ids & test_ids)
        self.assertEqual(set(counts),set(wx.COMPETITIONS))
        self.assertEqual(len(test),60)

if __name__ == "__main__":
    unittest.main()
