import unittest

import headless_development_iteration as loop
from headless_robust_sweep import scenarios
from headless_weight_sweep import BASELINE
from opening_score import RULES, component_points, score


class OriginalRubricTest(unittest.TestCase):
    def test_partial_weights_equal_full_score_components(self):
        raw = {key: scale for key,(_,scale) in RULES["metrics"].items()}
        parts = {k:raw[k] for k in loop.MODELED}
        self.assertEqual(component_points(parts),
                         {k:score(raw)["points"][k] for k in loop.MODELED})
        self.assertEqual(sum(RULES["metrics"][k][0] for k in parts),55)
        with self.assertRaises(ValueError):
            score(parts)

    def test_endpoint_has_only_modeled_fields(self):
        cases,_ = scenarios()
        raw,jobs = loop.fixture(cases[0][2])
        result = loop.rollout(raw,jobs,BASELINE)
        self.assertEqual(set(result["raw"]),set(loop.MODELED))
        self.assertEqual(result["points"],round(sum(result["components"].values()),4))
        self.assertNotIn("capital_held",result["components"])
        self.assertTrue(all(t<=60 for t in result["settler_turns"]))
        self.assertEqual(result,loop.rollout(raw,jobs,BASELINE))


if __name__ == "__main__":
    unittest.main()
