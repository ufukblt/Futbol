import json, tempfile, unittest
from pathlib import Path
from pitchapi_team_strength_builder import build

def match(mid, day, home_id, home, away_id, away, hxg, axg, observed=None):
    stamp = observed or f"{day}T22:00:00Z"
    return {"match_id": mid, "league": "Premier League", "date": day[:10],
            "time_utc": f"{day}T18:00:00Z", "status": "finished",
            "home_team_id": home_id, "home_team": home,
            "away_team_id": away_id, "away_team": away,
            "home_xg": hxg, "away_xg": axg, "xg_complete": True,
            "home_npxg": max(0.0, hxg-0.1), "away_npxg": max(0.0, axg-0.05),
            "home_penalty_xg": 0.1, "away_penalty_xg": 0.05, "npxg_complete": True,
            "observed_at_utc": stamp, "shot_payload_sha256": mid.replace("m_", "a").ljust(64,"a")[:64],
            "match_payload_sha256": mid.replace("m_", "b").ljust(64,"b")[:64]}

class PitchApiTeamStrengthBuilderTests(unittest.TestCase):
    def build_temp(self, matches, fixture_rows):
        td=tempfile.TemporaryDirectory()
        root=Path(td.name)
        data={"schema":"pitchapi-match-team-xg-v1","matches":matches}
        mp=root/"matches.json"; mp.write_text(json.dumps(data),encoding="utf-8")
        fp=root/"fixtures.csv"
        headers="fixture_id,league,home,away,home_team_id,away_team_id,kickoff_utc,input_cutoff_utc\n"
        fp.write_text(headers+fixture_rows,encoding="utf-8")
        return td, mp, fp

    def test_uses_last_five_exact_id_venue_and_cutoff(self):
        rows=[]
        for i in range(6):
            day=f"2026-12-{str(1+i).zfill(2)}"
            rows.append(match(f"m_H{i}",day,"t_H","Home FC",f"t_O{i}","Other",1+i/10,0.5))
            rows.append(match(f"m_A{i}",day,f"t_OA{i}","OtherAway","t_A","Away FC",0.4,1+i/10))
        td,mp,fp=self.build_temp(rows,"fx1,Premier League,Home FC,Away FC,t_H,t_A,2026-12-10T18:00:00Z,2026-12-09T23:00:00Z\n")
        with td:
            result=build(mp,fp)
        self.assertEqual(len(result["team_strength"]),2)
        home=next(x for x in result["team_strength"] if x["venue"]=="home")
        away=next(x for x in result["team_strength"] if x["venue"]=="away")
        self.assertEqual(home["games"],5)
        self.assertEqual(away["games"],5)
        self.assertEqual(home["source"],"pitchapi_team_last5")
        self.assertEqual(home["team_id"],"t_H")
        self.assertEqual(away["team_id"],"t_A")
        self.assertAlmostEqual(home["npxg_for"], 1.2)
        self.assertAlmostEqual(away["npxg_for"], 1.25)
        self.assertTrue(home["npxg_complete"])
        self.assertTrue(away["npxg_complete"])

    def test_same_team_id_but_different_name_is_rejected(self):
        rows=[match(f"m_{i}",f"2026-12-{i+1:02d}","t_H","Different Name",f"t_O{i}","Other",1,0.5) for i in range(3)]
        td,mp,fp=self.build_temp(rows,"fx1,Premier League,Home FC,Away FC,t_H,t_A,2026-12-10T18:00:00Z,2026-12-09T23:00:00Z\n")
        with td:
            result=build(mp,fp)
        self.assertTrue(any(x["reason"]=="TEAM_ID_NAME_CONFLICT" for x in result["rejections"]))

    def test_insufficient_history_is_missing_not_zero(self):
        rows=[match(f"m_{i}",f"2026-12-{i+1:02d}","t_H","Home FC",f"t_O{i}","Other",1,0.5) for i in range(2)]
        td,mp,fp=self.build_temp(rows,"fx1,Premier League,Home FC,Away FC,t_H,t_A,2026-12-10T18:00:00Z,2026-12-09T23:00:00Z\n")
        with td:
            result=build(mp,fp)
        self.assertEqual(result["team_strength"],[])
        self.assertTrue(any(x["reason"]=="INSUFFICIENT_VENUE_HISTORY" for x in result["rejections"]))

    def test_rejects_cutoff_at_or_after_kickoff(self):
        td,mp,fp=self.build_temp([],"fx1,Premier League,Home FC,Away FC,t_H,t_A,2026-12-10T18:00:00Z,2026-12-10T18:00:00Z\n")
        with td:
            result=build(mp,fp)
        self.assertTrue(any(x["reason"]=="CUTOFF_NOT_BEFORE_KICKOFF" for x in result["rejections"]))


    def test_reuses_team_venue_feature_across_multiple_upcoming_fixtures(self):
        rows=[]
        for i in range(3):
            day=f"2026-12-{i+1:02d}"
            rows.append(match(f"m_H{i}",day,"t_H","Home FC",f"t_O{i}","Opponent",1.1,0.5))
            rows.append(match(f"m_A1_{i}",day,f"t_OA{i}","Other Home","t_A1","Away One",0.4,1.0))
            rows.append(match(f"m_A2_{i}",day,f"t_OB{i}","Other Home","t_A2","Away Two",0.4,1.2))
        fixtures = chr(10).join([
            "fx1,Premier League,Home FC,Away One,t_H,t_A1,2026-12-10T18:00:00Z,2026-12-09T23:00:00Z",
            "fx2,Premier League,Home FC,Away Two,t_H,t_A2,2026-12-11T18:00:00Z,2026-12-09T23:00:00Z",
            ""
        ])
        td,mp,fp=self.build_temp(rows,fixtures)
        with td:
            result=build(mp,fp)
        self.assertEqual(len(result["team_strength"]),3)
        self.assertEqual(result["reused_team_venue_features"],1)
        self.assertFalse(any(x["reason"]=="DUPLICATE_TEAM_VENUE_IN_SLATE" for x in result["rejections"]))
        home_rows=[x for x in result["team_strength"] if x["team_id"]=="t_H" and x["venue"]=="home"]
        self.assertEqual(len(home_rows),1)

if __name__=="__main__":
    unittest.main()
