"""Economic witness bounded to the captured FR3 T17 -> T18 second city."""

import unittest

import headless_opening as opening
from headless_catalog_campaign import exact_scaled, housing_multiplier


class CapturedFR3NewCityTest(unittest.TestCase):
    def test_housing_cap_is_not_reported_food_surplus(self):
        # Only the observed worked tile is admitted for this bounded replay.
        # Another city's tile assignment, later growth and loyalty are not inferred.
        row = opening.demo_snapshot()
        row["map_id"] = "fr3-second-city-observed-tiles-replay"
        row["city"].update(turn=17, population=1, food_stock=0, gold_stock=0,
                           base_yield=dict(food=2, production=1, gold=3))
        row["tiles"] = [dict(row["tiles"][0], id="2953", improvement=None,
                             **{"yield": dict(food=1, production=1, gold=0)})]
        row["growth_thresholds"] = {"1": 7}
        row["project"] = dict(id="UNIT_SLINGER", production_cost=17)
        state = opening.snapshot(row)
        produced, worked = opening.total_yield(state)
        self.assertEqual((produced.output(), worked),
                         ({"food": 3, "production": 2, "gold": 3}, ("2953",)))

        class ObservedHousing:
            def growth(self, state, surplus):
                return exact_scaled(surplus, housing_multiplier(state.population, 2))

            def production(self, state, base):
                return base

        _, default = opening.step(state, "hold")
        last, paired = opening.step(state, "hold", rate_rules=ObservedHousing())
        self.assertEqual(default["food_stock"], 1)
        self.assertEqual((last.turn, last.population, paired["food_stock"],
                          paired["growth_food_applied"], paired["production_stock"]),
                         (18, 1, .5, .5, 2))
