import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from fetch_strikerapi_data_status import fetch

class StrikerAPIDataStatusProbeTests(unittest.TestCase):
    def test_writes_timestamped_hashed_status_payload(self):
        payload={"data":{"as_of":"2026-12-12T23:30:00Z","datasets":[
            {"dataset":"games","status":"fresh","last_updated":"2026-12-12T23:00:00Z"}]}}
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"status.json"
            with patch("fetch_strikerapi_data_status.post",return_value=(payload,200,{})):
                result=fetch(out,"test-key")
            saved=json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(saved["data"]["datasets"][0]["status"],"fresh")
            self.assertEqual(len(saved["sha256"]),64)
            self.assertEqual(result["http_status"],200)

if __name__=="__main__":unittest.main()
