import unittest
from pathlib import Path

class PitchAPIHistoryReaderPaginationTests(unittest.TestCase):
    def test_pagination_uses_range_without_global_500_row_limit(self):
        source = Path("supabase/functions/pitchapi-history-read/index.ts").read_text(encoding="utf-8")
        self.assertIn('const pageSize = 500;', source)
        self.assertIn('range: \u0060\u0024{offset}-\u0024{offset + pageSize - 1}\u0060', source)
        self.assertNotIn('limit: "500"', source)
        self.assertIn('if (batch.length < pageSize) return { ok: true, rows, detail: "" };', source)

if __name__ == "__main__":
    unittest.main()
