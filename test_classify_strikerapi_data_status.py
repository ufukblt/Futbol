import tempfile,unittest
from pathlib import Path
from classify_strikerapi_data_status import classify,write_github_outputs

class ProviderStatusClassificationTests(unittest.TestCase):
    def test_events_dataset_can_be_used_when_plays_is_absent(self):
        result=classify({"data":{"datasets":[
            {"dataset":"games","status":"fresh"},
            {"dataset":"events","status":"fresh"},
            {"dataset":"odds","status":"stale"}]}})
        self.assertTrue(result["games_fresh"])
        self.assertTrue(result["events_fresh"])
        self.assertFalse(result["plays_fresh"])
        self.assertFalse(result["odds_fresh"])

    def test_stale_plays_is_not_overridden_by_events_fresh(self):
        result=classify({"datasets":[
            {"dataset":"plays","status":"stale"},
            {"dataset":"events","status":"fresh"}]})
        self.assertFalse(result["events_fresh"])

    def test_missing_and_unknown_datasets_fail_closed(self):
        result=classify({"data":{"datasets":[{"dataset":"games","status":"unknown"}]}})
        self.assertFalse(any(result.values()))

    def test_github_output_uses_real_newline_delimiters(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"outputs"
            write_github_outputs({"games_fresh":True,"events_fresh":False},path)
            self.assertEqual(path.read_text(encoding="utf-8"),"games_fresh=true\nevents_fresh=false\n")
            self.assertNotIn("\\n",path.read_text(encoding="utf-8"))

if __name__=="__main__":unittest.main()
