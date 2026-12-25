"""Regression tests for method comparison and treatment of unknown features."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from compare_methods import METHODS, compare


class MethodComparisonTests(unittest.TestCase):
    def test_deterministic_results_and_overlap(self):
        features = pd.DataFrame(
            {"varied": [0, 1, 2, 3, 4, 5, 6, 7, 8, 100],
             "constant": [2] * 10, "unknown": [np.nan] * 10},
            index=[f"S{i:02d}" for i in range(10)],
        )
        first, summary, overlap, meta = compare(features, {"S09"}, .1)
        second, _, _, _ = compare(features, {"S09"}, .1)
        pd.testing.assert_frame_equal(first, second)
        self.assertTrue(first.loc["S09", "IQR"])
        self.assertEqual(summary.iloc[0]["flagged_sensors"], 1)
        self.assertEqual(set(overlap.index), set(METHODS))
        self.assertTrue((overlap == overlap.T).all().all())
        self.assertIn("constant", meta["constant_features_excluded"])
        self.assertIn("unknown", meta["all_missing_features_excluded"])
        self.assertTrue(first["unknown"].isna().all())

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            compare(pd.DataFrame({"a": [1, 2, 3]}), set())
        with self.assertRaises(ValueError):
            compare(pd.DataFrame({"a": [1] * 5}), set())


if __name__ == "__main__":
    unittest.main()
