from pathlib import Path
import unittest


class StrikerAPIAutomationGuardTests(unittest.TestCase):
    def test_paid_strikerapi_workflow_has_no_schedule(self):
        workflow = (Path(__file__).parent / ".github/workflows/private-strikerapi-results-fixtures.yml").read_text(encoding="utf-8")
        self.assertNotIn("\n  schedule:\n", workflow)
        self.assertIn("vars.ENABLE_STRIKERAPI_PAID_CALLS == 'true'", workflow)
        self.assertIn("vars.ENABLE_STRIKERAPI_PAID_CALLS != 'true'", workflow)

if __name__ == "__main__":
    unittest.main()
