#!/usr/bin/env python3
"""Sanity checks on synthetic data: no real-looking PHI leaks, leakage logic, eval misses are expected."""
import json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from extract import extract_all
from match import match_all
from route import route_all
from eval import evaluate


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.extracted = extract_all(use_llm=False)
        cls.matched = match_all(cls.extracted)
        cls.routed = route_all(cls.matched)
        cls.labels = json.loads((ROOT / "data" / "labels.json").read_text())

    def test_ten_docs(self):
        self.assertEqual(len(self.extracted), 10)
        self.assertEqual(len(self.labels), 10)

    def test_synthetic_watermark_on_text_docs(self):
        for p in (ROOT / "data" / "referrals").glob("text_*.txt"):
            text = p.read_text()
            self.assertIn("SYNTHETIC DEMO DATA", text)

    def test_leaked_ids(self):
        leaked = {r["referral_id"] for r in self.matched if r["match_status"] == "leaked"}
        self.assertEqual(leaked, {"REF-001", "REF-003", "REF-006", "REF-007", "REF-010"})

    def test_scheduled_ids(self):
        scheduled = {r["referral_id"] for r in self.matched if r["match_status"] == "scheduled"}
        self.assertEqual(scheduled, {"REF-002", "REF-004", "REF-008", "REF-009"})

    def test_ineligible_payer(self):
        casey = next(r for r in self.routed if r["referral_id"] == "REF-006")
        self.assertFalse(casey["eligible"])
        self.assertEqual(casey["route_queue"], "eligibility_hold")

    def test_prior_auth_ortho(self):
        avery = next(r for r in self.routed if r["referral_id"] == "REF-010")
        self.assertTrue(avery["prior_auth_required"])
        self.assertEqual(avery["route_queue"], "prior_auth_queue")

    def test_eval_flags_intentional_messes(self):
        result = evaluate(self.extracted, self.labels)
        miss_keys = {(m["referral_id"], m["field"]) for m in result["misses"]}
        self.assertIn(("REF-004", "patient_name"), miss_keys)
        self.assertIn(("REF-008", "dob"), miss_keys)
        self.assertGreaterEqual(result["micro_precision"], 0.9)
        self.assertGreaterEqual(result["micro_recall"], 0.9)


if __name__ == "__main__":
    unittest.main()
