from dataclasses import replace
import unittest

from evaluation import errors, evaluate, fit, predict, run
from signals import SPLIT, STEP, clean, source


class Evaluation(unittest.TestCase):
    def setUp(self):
        self.grid, _ = clean(source())
        self.models = fit(self.grid)
        self.triple = [self.grid[SPLIT + n * STEP] for n in (-2, -1, 0)]
        self.est = predict(*self.triple, self.models)[1]

    def test_hand_calculation(self):
        # Residuals at two observations are -3 and +4 kW.
        actual = self.grid[SPLIT].power_kw
        a = evaluate(replace(self.est, value=actual + 3), self.grid)
        b = evaluate(replace(self.est, value=actual - 4), self.grid)
        self.assertEqual((a, b), (-3., 4.))
        self.assertEqual(errors([a, b]), {"mae_kw": 3.5, "rmse_kw": 3.5355})

    def test_alignment_checks(self):
        for defect, message in [
            (replace(self.est, target=SPLIT + STEP), "target shift"),
            (replace(self.est, sources=(SPLIT,)), "Future leakage"),
            (replace(self.est, origin=SPLIT + 17 * STEP, target=SPLIT + 18 * STEP), "Missing target"),
        ]:
            with self.assertRaisesRegex(ValueError, message):
                evaluate(defect, self.grid)

    def test_no_target_leakage(self):
        older, prev, now = self.triple
        modified = replace(now, power_kw=777, load_pct=89)
        self.grid[SPLIT] = modified
        self.assertEqual(self.models, fit(self.grid))
        a = predict(older, prev, now, self.models)
        b = predict(older, prev, modified, self.models)
        self.assertNotEqual(a[0].value, b[0].value)
        self.assertEqual(a[1:], b[1:])

    def test_common_test_set(self):
        rows, report = run(self.grid)
        self.assertEqual(len(rows), 3 * 87)
        self.assertEqual(report["training_targets"], 271)
        for i in range(0, len(rows), 3):
            self.assertEqual(len({r["target_utc"] for r in rows[i:i + 3]}), 1)
            self.assertGreaterEqual(rows[i]["target_utc"], SPLIT.isoformat())
