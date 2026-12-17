import unittest
from datetime import date

from research_validation_xgmind_static_prior import evaluate_static_prior, build_xg_prior_coverage


class XGMindStaticPriorTests(unittest.TestCase):
    def make_rows(self, target_xg=999.0):
        rows = []
        # Three strictly pre-season results per side; all from the independent
        # XGMind prior cohort. Four teams give both sides adequate xG history.
        prior = [
            ("2025-08-01", "A", "B", 2, 0, 1.8, 0.4),
            ("2025-08-08", "C", "A", 1, 1, 0.8, 1.2),
            ("2025-08-15", "B", "C", 0, 2, 0.3, 1.9),
            ("2025-08-22", "A", "D", 1, 0, 1.4, 0.5),
            ("2025-08-29", "D", "B", 0, 1, 0.4, 1.1),
            ("2025-09-05", "C", "D", 2, 1, 1.6, 0.9),
            ("2025-09-12", "B", "A", 1, 2, 0.7, 1.5),
            ("2025-09-19", "D", "C", 0, 1, 0.5, 1.0),
            ("2025-09-26", "A", "C", 2, 1, 1.7, 0.8),
        ]
        for day, home, away, hg, ag, hxg, axg in prior:
            rows.append({
                "league": "Premier League", "date": date.fromisoformat(day),
                "home": home, "away": away, "home_key": home, "away_key": away,
                "hg": hg, "ag": ag, "hxg": hxg, "axg": axg,
            })
        targets = [
            ("2026-08-01", "A", "B", 1, 0),
            ("2026-08-08", "C", "D", 0, 1),
            ("2026-08-15", "B", "A", 2, 2),
            ("2026-09-01", "A", "D", 1, 1),
        ]
        for day, home, away, hg, ag in targets:
            rows.append({
                "league": "Premier League", "date": date.fromisoformat(day),
                "home": home, "away": away, "home_key": home, "away_key": away,
                "hg": hg, "ag": ag, "hxg": target_xg, "axg": target_xg,
            })
        return sorted(rows, key=lambda x: (x["date"], x["league"], x["home"], x["away"]))

    def test_static_prior_xg_remains_available_in_later_current_season_windows(self):
        details = evaluate_static_prior(self.make_rows(), date(2026, 7, 1))
        self.assertEqual(len(details["xg"]), 4)
        self.assertEqual(len(details["harman50"]), 4)
        self.assertEqual(len(details["form"]), 4)

    def test_current_season_xg_is_never_used_in_static_prior_predictions(self):
        a = evaluate_static_prior(self.make_rows(target_xg=999.0), date(2026, 7, 1))
        b = evaluate_static_prior(self.make_rows(target_xg=0.01), date(2026, 7, 1))
        self.assertEqual(
            [(r["date"], r["home"], r["away"], r["log_loss"]) for r in a["xg"]],
            [(r["date"], r["home"], r["away"], r["log_loss"]) for r in b["xg"]],
        )
        self.assertTrue(all(r["xg_prior_cutoff"] == "2026-07-01" for r in a["xg"]))

    def test_prior_coverage_report_counts_target_teams_with_minimum_xg_history(self):
        rows = self.make_rows()
        coverage = build_xg_prior_coverage(rows, date(2026, 7, 1))
        pl = coverage["Premier League"]
        self.assertEqual(pl["prior_matches"], 9)
        self.assertEqual(pl["prior_matches_with_both_xg"], 9)
        self.assertEqual(pl["target_teams"], 4)
        self.assertEqual(pl["target_teams_with_min_history"], 4)
        self.assertEqual(pl["target_teams_below_min_history"], [])

    def test_static_prior_is_strictly_pre_season(self):
        rows = self.make_rows()
        rows.append({
            "league": "Premier League", "date": date(2026, 7, 1),
            "home": "A", "away": "B", "home_key": "A", "away_key": "B",
            "hg": 9, "ag": 0, "hxg": 50.0, "axg": 0.0,
        })
        baseline = evaluate_static_prior(self.make_rows(), date(2026, 7, 1))
        details = evaluate_static_prior(rows, date(2026, 7, 1))
        self.assertEqual(len(details["xg"]), 5)
        baseline_by_key = {(r["date"], r["home"], r["away"]): r["log_loss"] for r in baseline["xg"]}
        for row in details["xg"]:
            key = (row["date"], row["home"], row["away"])
            if key in baseline_by_key:
                self.assertEqual(row["log_loss"], baseline_by_key[key])


if __name__ == "__main__":
    unittest.main()
