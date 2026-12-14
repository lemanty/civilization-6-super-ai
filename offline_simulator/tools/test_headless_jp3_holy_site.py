"""A bounded JP3 replay: use measured city rates rather than predict workers."""

import unittest

import headless_opening as sim


class JP3HolySiteProduction(unittest.TestCase):
    def test_t10_t12_holy_site_doubles_production_not_quote(self):
        row = sim.demo_snapshot()
        row["map_id"] = "jp3-holy-site-observed-rates"
        row["city"].update(turn=10, production_stock=0,
                           base_yield=dict(food=4, production=10, gold=0))
        row["tiles"] = []
        row["project"] = dict(id="DISTRICT_HOLY_SITE", production_cost=29)
        state = sim.snapshot(row)

        class ObservedRates:
            def growth(self, state, nominal):
                return nominal

            def production(self, state, base):
                return 2 * base

        after, first = sim.step(state, "hold", rate_rules=ObservedRates())
        self.assertEqual((after.turn, first["production_stock"]), (11, 20))
        # Native worker output changed after T10; take the measured 9 as input.
        from dataclasses import replace
        after = replace(after, city_base_yield=replace(after.city_base_yield, production=9000))
        end, second = sim.step(after, "hold", rate_rules=ObservedRates())
        self.assertEqual((end.turn, second["project_completed_turn"],
                          second["gross_production_above_cost"]), (12, 12, 9))
        # Gross 9 excess was not added to the shrine: first observed tick was
        # 9 at base 9. This regression deliberately does not assign credit.
