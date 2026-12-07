"""Seeded property and fuzz tests for the parser and validation safety boundary."""
from __future__ import annotations

import json
import math
import os
import random
import time
import unittest

from scientific_core import contract as C
from scientific_core.cli import op_execute, op_interpret, op_validate
from scientific_core.parsers import OfflineStubParser
from scientific_core.validation.engine import validate_settings
from scientific_core.validation.report import ValidatedSettings


SEED = 0x5333
DEFAULT_ITERS = 2000


def iterations() -> int:
    try:
        return max(1, int(os.environ.get("S3W_FUZZ_ITERS", DEFAULT_ITERS)))
    except ValueError:
        return DEFAULT_ITERS


def random_json(rng: random.Random, depth: int = 0):
    if depth >= 4:
        choices = ("none", "bool", "int", "float", "str")
    else:
        choices = ("none", "bool", "int", "float", "str", "list", "dict")
    kind = rng.choice(choices)
    if kind == "none":
        return None
    if kind == "bool":
        return rng.choice((True, False))
    if kind == "int":
        return rng.randint(-10**30, 10**30)
    if kind == "float":
        return rng.choice((float("nan"), float("inf"), float("-inf"), -0.0, 1e308, 5e-324,
                           rng.uniform(-1e308, 1e308)))
    if kind == "str":
        alphabet = "abcXYZ012_- \t\nkgmsN\u00b7\u0394\u041a\u043a"
        return "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 80)))
    if kind == "list":
        return [random_json(rng, depth + 1) for _ in range(rng.randint(0, 5))]
    return {("key" + str(i)): random_json(rng, depth + 1) for i in range(rng.randint(0, 5))}


def random_candidate(rng: random.Random):
    candidate = {}
    names = C.FIELD_ORDER
    if rng.random() < 0.8:
        candidate["model"] = rng.choice(("damped_spring", "plasma", None, 7, True))
    for name in names:
        if rng.random() < 0.2:
            continue
        mode = rng.choice(("quantity", "bare", "wrong", "missing", "extra", "unit"))
        spec = C.field_specs()[name]
        if mode == "quantity":
            value = rng.choice((rng.uniform(-100, 100), rng.choice((0, 1, 500, -0.0)), float("nan"), float("inf")))
            unit_names = list(spec["units"].keys())
            unit = rng.choice((unit_names[0], unit_names[-1], "kg" if name != "mass" else "g",
                               "KG", " \tkg ", "\u043a\u0433", "wrong"))
            candidate[name] = {"value": value, "unit": unit}
        elif mode == "bare":
            candidate[name] = rng.choice((rng.randint(-10, 100), rng.uniform(-10, 100), True))
        elif mode == "wrong":
            candidate[name] = random_json(rng)
        elif mode == "missing":
            candidate[name] = rng.choice(({}, {"unit": "kg"}, {"value": 1}))
        elif mode == "extra":
            unit_names = list(spec["units"].keys())
            candidate[name] = {"value": 1, "unit": unit_names[0], "__proto__": "x", "code": "run"}
        else:
            candidate[name] = {"value": 1, "unit": random_json(rng)}
    if rng.random() < 0.25:
        candidate[rng.choice(("tool_calls", "__proto__", "code", "extra"))] = random_json(rng)
    return candidate


class FuzzProperties(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rng = random.Random(SEED)

    def make_cases(self):
        return [random_candidate(random.Random(SEED + i)) for i in range(iterations())]

    def test_validate_never_raises(self):
        rng = random.Random(SEED)
        for i in range(iterations()):
            candidate = rng.choice((random_candidate(rng), random_json(rng)))
            with self.subTest(seed=SEED, i=i, candidate=repr(candidate)[:500]):
                try:
                    validate_settings(candidate)
                except Exception as exc:
                    self.fail(f"validator raised {type(exc).__name__}: {exc}; seed={SEED}, i={i}")

    def test_disposition_invariants(self):
        rng = random.Random(SEED)
        for i in range(iterations()):
            candidate = random_candidate(rng)
            report = validate_settings(candidate)
            d = report.to_dict()
            with self.subTest(seed=SEED, i=i, candidate=repr(candidate)[:500]):
                if d["disposition"] == "valid":
                    self.assertIsInstance(report.settings, ValidatedSettings)
                    self.assertFalse(any(issue.severity == "error" for issue in report.issues))
                    for name, value in report.settings.to_dict().items():
                        if name != "model":
                            spec = C.field_specs()[name]
                            self.assertGreaterEqual(value, spec["min"])
                            self.assertLessEqual(value, spec["max"])
                self.assertEqual(report.settings is None, d["disposition"] != "valid")
                if d["disposition"] == "reject":
                    self.assertTrue(any(issue.kind == "reject" for issue in report.issues))
                if d["disposition"] == "clarify":
                    self.assertTrue(report.errors())
                    self.assertFalse(any(issue.kind == "reject" for issue in report.issues))

    def test_soundness_against_schema_json(self):
        rng = random.Random(SEED)
        contract = C.load_contract()
        ex = contract["x-s3w"]
        for i in range(iterations()):
            report = validate_settings(random_candidate(rng))
            if not report.valid:
                continue
            with self.subTest(seed=SEED, i=i):
                si = report.settings.to_dict()
                for name in C.FIELD_ORDER:
                    spec = contract["properties"][name]["x-s3w"]
                    units = spec["units"]
                    value = si[name]
                    self.assertGreaterEqual(value, spec["min"])
                    self.assertLessEqual(value, spec["max"])
                    self.assertTrue(math.isfinite(value))
                self.assertLessEqual(report.derived.get("n_steps", 0), ex["max_steps"])

    def test_idempotence_and_no_forge(self):
        rng = random.Random(SEED)
        for i in range(iterations()):
            report = validate_settings(random_candidate(rng))
            if report.valid:
                settings = report.settings.to_dict()
                canonical = {"model": settings["model"]}
                for name, value in settings.items():
                    if name == "model":
                        continue
                    canonical[name] = {"value": value, "unit": C.field_specs()[name]["canonical_unit"]}
                second = validate_settings(canonical)
                with self.subTest(seed=SEED, i=i):
                    self.assertTrue(second.valid)
                    self.assertEqual(second.settings.to_dict(), settings)
                    self.assertEqual(validate_settings(canonical).to_dict(), second.to_dict())
        with self.assertRaises(PermissionError):
            ValidatedSettings("damped_spring", 1, 20, 0.8, 0.1, 0, 5, 0.01)

    def test_unit_scaling(self):
        rng = random.Random(SEED)
        cases = (
            ("mass", ("g", "kg"), ((500, "g"), (0.5, "kg"))),
            ("x0", ("cm", "m", "mm"), ((100, "cm"), (1, "m"), (1000, "mm"))),
            ("duration", ("ms", "s"), ((5000, "ms"), (5, "s"))),
        )
        for name, allowed, variants in cases:
            for i in range(100):
                candidate = {"model": "damped_spring",
                             "mass": {"value": 1, "unit": "kg"},
                             "stiffness": {"value": 20, "unit": "N/m"},
                             "damping": {"value": 0.8, "unit": "N·s/m"},
                             "x0": {"value": 0.1, "unit": "m"},
                             "v0": {"value": 0, "unit": "m/s"},
                             "duration": {"value": 5, "unit": "s"},
                             "dt": {"value": 0.01, "unit": "s"}}
                candidate[name] = {"value": variants[i % len(variants)][0],
                                   "unit": variants[i % len(variants)][1]}
                report = validate_settings(candidate)
                with self.subTest(field=name, i=i):
                    self.assertTrue(report.valid)
                    si = report.settings.to_dict()[name]
                    self.assertTrue(math.isclose(si, float(candidate[name]["value"]) *
                                                C.field_specs()[name]["units"][candidate[name]["unit"]],
                                                rel_tol=1e-12, abs_tol=1e-12))

    def test_parser_never_raises_and_backtracking_is_bounded(self):
        rng = random.Random(SEED)
        parser = OfflineStubParser()
        for i in range(iterations()):
            text = "".join(rng.choice("abcXYZ012 \u0394\u043a\n-") for _ in range(rng.randint(0, 500)))
            if i % 25 == 0:
                text = "1" * 5000
            if i % 100 == 0:
                text = "nested " * 1000
            with self.subTest(seed=SEED, i=i, text=repr(text[:100])):
                candidate, meta = parser.parse(text)
                self.assertTrue(set(candidate).issubset(set(C.FIELD_ORDER) | {"model"}))
        adversarial = "mass " + ("9" * 5000) + " " + ("kg " * 20000)
        start = time.perf_counter()
        parser.parse(adversarial)
        elapsed = time.perf_counter() - start
        self.assertLess(elapsed, 1.0)

    def test_bridge_operations_never_raise(self):
        rng = random.Random(SEED)
        parser = OfflineStubParser()
        for i in range(iterations()):
            text = random_json(rng)
            for call in (
                lambda: op_interpret({"prompt": text if isinstance(text, str) else str(text),
                                      "mode": "feedback", "provider": "offline"}),
                lambda: op_validate({"settings": random_candidate(rng)}),
                lambda: op_execute({"settings": random_candidate(rng)}),
            ):
                with self.subTest(seed=SEED, i=i):
                    result = call()
                    self.assertIsInstance(result, dict)
                    self.assertTrue("result" not in result)

    # Fixed inputs that previously exposed failures should remain as explicit regressions.
    def test_regression_mixed_keys(self):
        # Sorting mixed candidate-key types once raised TypeError.
        report = validate_settings({0: "x", "model": "damped_spring"})
        self.assertIn(report.disposition, ("clarify", "reject"))

    def test_regression_huge_integer(self):
        # math.isfinite on a huge integer once raised OverflowError.
        candidate = {"model": "damped_spring",
                     "mass": {"value": 10**1000, "unit": "kg"}}
        report = validate_settings(candidate)
        self.assertIn(report.disposition, ("clarify", "reject"))


if __name__ == "__main__":
    unittest.main()
