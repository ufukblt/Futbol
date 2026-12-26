from pathlib import Path
import unittest

class PitchAPILiveWorkflowGuardTests(unittest.TestCase):
    def test_no_match_sentinels_are_defined_and_checked(self):
        workflow = (Path(__file__).parent / ".github/workflows/pitchapi-live-verification.yml").read_text(encoding="utf-8")
        self.assertIn("NO_MATCHES_IN_WINDOW", workflow)
        self.assertIn("NO_COMPLETED_MATCHES_IN_WINDOW", workflow)
        self.assertIn("no_match_window=(root/'NO_MATCHES_IN_WINDOW').exists() or (root/'NO_COMPLETED_MATCHES_IN_WINDOW').exists()", workflow)

    def test_normalization_summary_defines_root_before_using_it(self):
        workflow = (Path(__file__).parent / ".github/workflows/pitchapi-live-verification.yml").read_text(encoding="utf-8")
        self.assertIn("root=pathlib.Path('/tmp/pitchapi_live_probe')", workflow)
        self.assertIn("if not d.get('matches_normalized') and not no_match_window:", workflow)

    def test_workflow_cannot_write_to_main_and_uses_sanitized_artifact(self):
        workflow = (Path(__file__).parent / ".github/workflows/pitchapi-live-verification.yml").read_text(encoding="utf-8")
        self.assertIn("contents: read", workflow)
        self.assertNotIn("contents: write", workflow)
        self.assertNotIn("git push origin HEAD:main", workflow)
        self.assertIn("actions/upload-artifact@v4", workflow)
        self.assertIn("pitchapi-sanitized-pipeline-summary-", workflow)

    def test_daily_free_snapshot_workflow_cannot_write_to_main(self):
        workflow = (Path(__file__).parent / ".github/workflows/daily-free-snapshot.yml").read_text(encoding="utf-8")
        self.assertIn("contents: read", workflow)
        self.assertNotIn("contents: write", workflow)
        self.assertNotIn("git push", workflow)
        self.assertNotIn("git commit", workflow)
        self.assertIn("actions/upload-artifact@v4", workflow)
        self.assertIn("phase1-hash-only-source-evidence-", workflow)

    def test_openplay_release_audit_cannot_write_to_main(self):
        workflow = (Path(__file__).parent / ".github/workflows/openplay-release-audit.yml").read_text(encoding="utf-8")
        self.assertIn("contents: read", workflow)
        self.assertNotIn("contents: write", workflow)
        self.assertNotIn("git push", workflow)
        self.assertNotIn("git commit", workflow)
        self.assertIn("actions/upload-artifact@v4", workflow)

    def test_11footy_release_audit_uses_read_only_permissions(self):
        workflow = (Path(__file__).parent / ".github/workflows/phase1-11footy-release-audit.yml").read_text(encoding="utf-8")
        self.assertIn("contents: read", workflow)
        self.assertNotIn("contents: write", workflow)
        self.assertNotIn("git push", workflow)
        self.assertIn("actions/upload-artifact@v4", workflow)

    def test_hash_audit_does_not_pass_empty_lock_payload(self):
        workflow = (Path(__file__).parent / ".github/workflows/pitchapi-live-verification.yml").read_text(encoding="utf-8")
        self.assertIn("LOCK_COUNT", workflow)
        self.assertIn("NOT_RUN_NO_LOCKS", workflow)
        self.assertIn("if [ \"$LOCK_COUNT\" -eq 0 ]; then", workflow)

if __name__ == "__main__":
    unittest.main()
