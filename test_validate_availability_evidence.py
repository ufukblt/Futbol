import tempfile, unittest
from pathlib import Path
from validate_availability_evidence import validate

class AvailabilityEvidenceTests(unittest.TestCase):
    def test_valid_evidence_requires_source_and_timestamp(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"e.csv"
            p.write_text("league,team,player,status,source_url,observed_at_utc,medical_reason\nPremier League,Arsenal,Player A,squad_absent,https://example.org/a,2026-12-12T10:00:00Z,\n",encoding="utf-8")
            r=validate(p)
            self.assertEqual(r["valid_count"],1)
    def test_absence_cannot_be_called_injury_without_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"e.csv"
            p.write_text("league,team,player,status,source_url,observed_at_utc,medical_reason\nPremier League,Arsenal,Player A,squad_absent,https://example.org/a,2026-12-12T10:00:00Z,injury\n",encoding="utf-8")
            r=validate(p)
            self.assertEqual(r["error_count"],1)

if __name__=="__main__": unittest.main()
