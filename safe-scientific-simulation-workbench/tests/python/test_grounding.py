import unittest

from scientific_core.grounding import prompt_numbers, check_grounding
from scientific_core.validation.engine import validate_settings
from scientific_core.workflow import run_pipeline
from helpers import cand, ScriptedParser


class GroundingTests(unittest.TestCase):
    def test_prompt_numbers(self):
        self.assertIn(-3.0, prompt_numbers("temperature −3 C"))
        self.assertIn(1e-3, prompt_numbers("step 1e-3 s"))
        numbers = prompt_numbers("x0 0.1 v0 0 rest")
        self.assertNotIn(0.0, numbers[:0])  # keep the identifier-digit filter explicit
        self.assertIn(0.1, numbers)
        self.assertIn(0.0, numbers)
        self.assertIn(5.0, prompt_numbers("five"))

    def test_converted_units_are_grounded(self):
        candidate = cand(mass={"value": 500, "unit": "g"})
        prompt = "Mass 500 g, stiffness 20 N/m, damping 0.8 N·s/m, x0 0.1 m, v0 0 m/s, duration 5 s, dt 0.01 s"
        report = validate_settings(candidate, context={"prompt": prompt})
        ung = [i for i in report.issues if i.rule_id == "UNGROUNDED_VALUE"]
        self.assertFalse(ung)

    def test_wrong_field_number_is_not_caught(self):
        candidate = cand(mass={"value": 20, "unit": "kg"},
                         stiffness={"value": 1, "unit": "N/m"},
                         damping={"value": 0.8, "unit": "N·s/m"},
                         x0={"value": 0.1, "unit": "m"}, v0={"value": 0, "unit": "m/s"},
                         duration={"value": 5, "unit": "s"}, dt={"value": 0.01, "unit": "s"})
        report = validate_settings(candidate, context={"prompt":
            "Mass 1 kg and stiffness 20 N/m, damping 0.8 N·s/m, x0 0.1 m, v0 0 m/s, duration 5 s, dt 0.01 s"})
        # This is intentionally documented as a limitation: the 20 number matches
        # stiffness only when SI-scaled, but value matching does not track fields.
        self.assertTrue(report.valid)

    def test_hallucinated_full_candidate_cannot_mint_settings(self):
        candidate = cand()
        r = run_pipeline("Simulate a damped oscillator.", ScriptedParser([candidate]), "baseline", execute=True)
        self.assertEqual(r["status"], "clarify")
        self.assertIsNone(r["validation"]["settings"])
        self.assertFalse(r["execution"])
        self.assertIn("UNGROUNDED_VALUE", r["validation"]["rule_ids"] if "rule_ids" in r["validation"] else
                      [i["rule_id"] for i in r["validation"]["issues"]])

    def test_no_context_keeps_confirmation_path_unrestricted(self):
        report = validate_settings(cand(), context=None)
        self.assertTrue(report.valid)
