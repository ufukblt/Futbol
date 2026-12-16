import unittest
from datetime import date\nfrom research_validation import metric_block, bootstrap_delta, reliability, validate_unique_matches, outcome_reliability, outcome_reliability_by_league, chronological_windows, filter_details_to_period, summarize_details

class ResearchValidationTests(unittest.TestCase):

    def test_evaluation_period_filters_targets_after_history_scoring(self):
        details={"form":[
            {"date":"2026-05-01","league":"Bundesliga","home":"A","away":"B"},
            {"date":"2026-08-01","league":"Bundesliga","home":"C","away":"D"},
            {"date":"2026-11-01","league":"Bundesliga","home":"E","away":"F"},
        ],"xg":[]}
        filtered=filter_details_to_period(details,date(2026,7,1),date(2026,10,1))
        self.assertEqual([x["date"] for x in filtered["form"]],["2026-08-01"])
        self.assertEqual(len(details["form"]),3)

    def test_summary_recomputed_from_filtered_evaluation_targets(self):
        row={"log_loss":0.8,"brier":0.4,"correct_1x2":True,"exact":True,
             "top3_hit":True,"within1":True,"top1_score_probability":0.2}
        summary=summarize_details({"form":[row],"xg":[]})
        self.assertEqual(summary["form"]["matches"],1)
        self.assertEqual(summary["form"]["exact_pct"],100.0)
        self.assertEqual(summary["xg"]["matches"],0)
        self.assertIsNone(summary["xg"]["log_loss"])

    def test_metric_block_keeps_top_three_separate(self):
        rows=[
            {"log_loss":0.8,"brier":0.5,"correct_1x2":True,"exact":False,
             "top3_hit":True,"within1":True,"top1_score_probability":0.12},
            {"log_loss":1.0,"brier":0.7,"correct_1x2":False,"exact":True,
             "top3_hit":True,"within1":False,"top1_score_probability":0.18},
        ]
        m=metric_block(rows)
        self.assertEqual(m["matches"],2)
        self.assertEqual(m["top3_exact_score_pct"],100.0)
        self.assertEqual(m["exact_score_pct"],50.0)

    def test_bootstrap_pairs_only_same_matches_and_is_reproducible(self):
        base=[
            {"date":"2026-01-01","league":"L","home":"A","away":"B","log_loss":1.0},
            {"date":"2026-01-02","league":"L","home":"C","away":"D","log_loss":1.0},
        ]
        challenger=[
            {"date":"2026-01-01","league":"L","home":"A","away":"B","log_loss":0.8},
            {"date":"2026-01-02","league":"L","home":"C","away":"D","log_loss":0.9},
            {"date":"2026-01-03","league":"L","home":"E","away":"F","log_loss":0.1},
        ]
        x=bootstrap_delta(challenger,base,iterations=200,seed=7)
        y=bootstrap_delta(challenger,base,iterations=200,seed=7)
        self.assertEqual(x,y)
        self.assertEqual(x["paired_matches"],2)
        self.assertAlmostEqual(x["delta_match_mean"],-0.15)
        self.assertEqual(x["date_clusters"],2)

    def test_duplicate_match_keys_are_rejected(self):
        row={"date":"2026-01-01","league":"L","home":"A","away":"B"}
        with self.assertRaises(ValueError):
            validate_unique_matches([row,row])
        self.assertEqual(validate_unique_matches([row]),1)

    def test_bootstrap_rejects_duplicate_keys_and_invalid_iterations(self):
        row={"date":"2026-01-01","league":"L","home":"A","away":"B","log_loss":1.0}
        with self.assertRaises(ValueError):
            bootstrap_delta([row,row],[row],iterations=200)
        for n in (0,99,1.5,True):
            with self.subTest(iterations=n):
                with self.assertRaises(ValueError):
                    bootstrap_delta([row],[row],iterations=n)

    def test_one_vs_rest_1x2_reliability(self):
        rows=[
            {"p_home":0.65,"p_draw":0.20,"p_away":0.15,"actual_outcome":0},
            {"p_home":0.62,"p_draw":0.23,"p_away":0.15,"actual_outcome":1},
            {"p_home":0.18,"p_draw":0.22,"p_away":0.60,"actual_outcome":2},
        ]
        result=outcome_reliability(rows)
        home_bin=next(x for x in result["home"] if x["probability_bin"]=="0.6-0.7")
        away_bin=next(x for x in result["away"] if x["probability_bin"]=="0.6-0.7")
        self.assertEqual(home_bin["matches"],2)
        self.assertEqual(home_bin["observed_outcome_pct"],50.0)
        self.assertEqual(away_bin["observed_outcome_pct"],100.0)

    def test_league_level_reliability_keeps_leagues_separate(self):
        details={"form":[
            {"league":"L1","p_home":0.6,"p_draw":0.2,"p_away":0.2,"actual_outcome":0},
            {"league":"L2","p_home":0.6,"p_draw":0.2,"p_away":0.2,"actual_outcome":2}],
            "xg":[]}
        result=outcome_reliability_by_league(details)
        self.assertEqual(result["L1"]["form"]["home"][0]["observed_outcome_pct"],100.0)
        self.assertEqual(result["L2"]["form"]["home"][0]["observed_outcome_pct"],0.0)

    def test_reliability_bins_report_observed_exact_rate(self):
        rows=[
            {"top1_score_probability":0.12,"exact":True},
            {"top1_score_probability":0.14,"exact":False},
        ]
        bins=reliability(rows)
        self.assertEqual(len(bins),1)
        self.assertEqual(bins[0]["observed_top1_exact_pct"],50.0)

    def test_chronological_windows_meet_each_league_minimum_when_feasible(self):
        leagues=["A","B"]
        dates=[f"2026-01-{d:02d}" for d in range(1,13)]
        form=[]
        for league in leagues:
            for i,date in enumerate(dates):
                form.append({"date":date,"league":league,"home":f"H{i}","away":f"V{i}"})
        chunks,feasible,info=chronological_windows({"form":form},leagues,minimum=4)
        self.assertTrue(feasible)
        self.assertEqual(len(chunks),3)
        self.assertTrue(all(sum(r["league"]==lg and (r["date"],r["league"],r["home"],r["away"]) in set(chunk[lg]) for r in form)>=4 for chunk in chunks for lg in leagues))
        self.assertEqual(info["strategy"],"LEAGUE_SPECIFIC_DATE_CLUSTER_CONTIGUOUS_BALANCED")

    def test_chronological_windows_fallback_does_not_weaken_gate(self):
        leagues=["A","B"]
        form=[{"date":f"2026-01-{i:02d}","league":"A","home":f"H{i}","away":f"V{i}"} for i in range(1,7)]
        chunks,feasible,info=chronological_windows({"form":form},leagues,minimum=2)
        self.assertFalse(feasible)
        self.assertEqual(info["strategy"],"LEAGUE_SPECIFIC_DATE_CLUSTER_INSUFFICIENT_SAMPLE")

    def test_chronological_windows_keeps_sparse_date_when_minimums_still_hold(self):
        leagues=["A","B"]
        form=[]
        # Sparse opening date: only league A has one match.
        form.append({"date":"2026-01-01","league":"A","home":"H0","away":"V0"})
        # Common active period has 6 matches per league, enough for 3 x 2.
        for league in leagues:
            for i in range(2,8):
                form.append({"date":f"2026-01-{i:02d}","league":league,"home":f"{league}H{i}","away":f"{league}V{i}"})
        chunks,feasible,info=chronological_windows({"form":form},leagues,minimum=2)
        self.assertTrue(feasible)
        self.assertEqual(info["strategy"],"LEAGUE_SPECIFIC_DATE_CLUSTER_CONTIGUOUS_BALANCED")
        self.assertEqual(len(chunks),3)
        for chunk in chunks:
            for league in leagues:
                self.assertGreaterEqual(sum(r["league"]==league and (r["date"],r["league"],r["home"],r["away"]) in set(chunk[league]) for r in form),2)

    def test_failed_partition_reports_date_cluster_sizes_and_best_near_miss(self):
        leagues=["Bundesliga"]
        counts=[1]*19+[42]
        form=[]
        day=1
        for count in counts:
            date=f"2026-01-{day:02d}"
            for i in range(count):
                form.append({"date":date,"league":"Bundesliga","home":f"H{day}-{i}","away":f"A{day}-{i}"})
            day+=1
        chunks,feasible,info=chronological_windows({"form":form},leagues,minimum=20)
        diag=info["league_diagnostics"]["Bundesliga"]
        self.assertFalse(feasible)
        self.assertEqual(sum(diag["date_cluster_sizes"]),61)
        self.assertEqual(len(diag["date_cluster_sizes"]),20)
        near=diag["best_unconstrained_partition"]
        self.assertEqual(sum(near["window_match_counts"]),61)
        self.assertEqual(near["minimum_window_matches"],min(near["window_match_counts"]))
        self.assertEqual(len(near["per_window_deficit"]),3)
        self.assertFalse(near["same_day_boundary_splits"])

    def test_chronological_windows_never_split_same_day_to_fake_minimum(self):
        leagues=["A"]
        form=[]
        # 61 matches over only two dates cannot form three date-cluster windows.
        for i in range(30):
            form.append({"date":"2026-01-01","league":"A","home":f"H{i:02d}","away":f"V{i:02d}"})
        for i in range(31):
            form.append({"date":"2026-01-02","league":"A","home":f"H{i+30:02d}","away":f"V{i+30:02d}"})
        chunks,feasible,info=chronological_windows({"form":form},leagues,minimum=20)
        self.assertFalse(feasible)
        self.assertEqual(info["strategy"],"LEAGUE_SPECIFIC_DATE_CLUSTER_INSUFFICIENT_SAMPLE")
        self.assertEqual(info["league_diagnostics"]["A"]["distinct_match_dates"],2)
        self.assertTrue(all(not chunk["A"] for chunk in chunks))

    def test_date_cluster_windows_assign_each_fixture_once(self):
        leagues=["A"]
        form=[]
        for day,count in enumerate([8,12,9,11,10,11],start=1):
            for i in range(count):
                form.append({"date":f"2026-01-{day:02d}","league":"A","home":f"H{day}-{i}","away":f"V{day}-{i}"})
        chunks,feasible,info=chronological_windows({"form":form},leagues,minimum=20)
        self.assertTrue(feasible)
        self.assertEqual(info["strategy"],"LEAGUE_SPECIFIC_DATE_CLUSTER_CONTIGUOUS_BALANCED")
        self.assertFalse(info["same_day_fixtures_split"])
        assigned=[key for chunk in chunks for key in chunk["A"]]
        self.assertEqual(len(assigned),len(set(assigned)))
        self.assertEqual(set(assigned),{(r["date"],r["league"],r["home"],r["away"]) for r in form})

if __name__=="__main__":
    unittest.main()
