import json
import tempfile
import unittest
from pathlib import Path

from scientific_core.evidence import collect
from scripts.build_evidence_report import build


class EvidenceTests(unittest.TestCase):
    def test_secret_refusal_writes_nothing(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "results" / "offline").mkdir(parents=True)
            fake = "s" + "k-" + ("A" * 20)
            (root / "results" / "offline" / "report.md").write_text(fake, encoding="utf-8")
            with self.assertRaises(RuntimeError):
                collect(root)
            self.assertFalse(list((root / "evidence").glob("*.zip")))

    def test_absent_live_results_wording(self):
        with tempfile.TemporaryDirectory() as td:
            text = build(Path(td))
            self.assertIn("No live-provider results have been recorded.", text)

    def test_fixture_numbers_and_mock_label(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            protocol = root / "results" / "mock" / "protocol.json"
            protocol.parent.mkdir(parents=True)
            protocol.write_text(json.dumps({
                "provider": "mock-synthetic", "parser": "mock-synthetic v1",
                "suite": {"name": "prompts/v1.json", "n_prompts": 10},
                "repeats": 1, "generated_at": "2026-01-01T00:00:00Z",
                "retry_policy": "smart",
            }), encoding="utf-8")
            text = build(root)
            self.assertIn("Plumbing only", text)
            self.assertIn("mock-synthetic", text)
            self.assertIn("10", text)
