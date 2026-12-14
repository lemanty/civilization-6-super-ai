import unittest

from headless_fr3_settler_q import fixture
from headless_offline_settler_policy import choose_site_action
from headless_unit_env import UnitEnv


class TestSettlerHeuristic(unittest.TestCase):
    def test_route_from_two_distinct_positions(self):
        for xy, expected in [((68, 35), 17), ((68, 36), 16)]:
            row = fixture()
            row["settler"]["xy"] = xy
            env = UnitEnv.from_row(row)
            obs = env.reset()
            edges = {(tuple(e["from"]), tuple(e["to"])): e["cost"] for e in row["edges"]}
            site = {tuple(t["xy"]): 10 for t in row["tiles"] if t["founding_observed_legal"]}
            for _ in range(10):
                action = choose_site_action(obs, edges, site)
                obs, _, done, _, info = env.step(action)
                self.assertTrue(info["accepted"])
                if done:
                    break
            self.assertTrue(obs["terminated"])
            self.assertEqual(obs["turn"], expected)
