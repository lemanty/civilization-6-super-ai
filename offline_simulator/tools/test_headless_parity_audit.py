import unittest

import headless_campaign as campaign
from headless_development_iteration import fixture
import headless_parity_audit as audit
from headless_robust_sweep import scenarios


class ParityRegressionTest(unittest.TestCase):
    def test_missing_growth_stops_strict_campaign_rather_than_waiting_silently(self):
        cases,_=scenarios()
        state,jobs=fixture(cases[0][2])
        with self.assertRaisesRegex(ValueError,"missing growth threshold.*pop 1"):
            campaign.campaign(state,jobs,60,"fixed-baseline",require_growth=True)
        original=campaign.campaign(state,jobs,60,"fixed-baseline")
        fresh=campaign.campaign(campaign.with_synthetic_growth(state),jobs,60,"fixed-baseline",
                                require_growth=True)
        self.assertEqual(original["end_state"]["production_per_turn"],5)
        self.assertGreater(fresh["end_state"]["production_per_turn"],5)
        self.assertLess(fresh["end_state"]["waiting_for_population_ticks"],
                        original["end_state"]["waiting_for_population_ticks"])

    def test_child_economy_requires_accepted_external_founding_and_turns(self):
        path=("MOVE_D0","MOVE_D0","WAIT","MOVE_D0","WAIT","MOVE_D0")
        a=audit.expansion(path)
        b=audit.expansion(path+("FOUND",))
        c=audit.expansion(("FOUND",)+path)
        self.assertEqual(a["first_settler_turn"],b["first_settler_turn"])
        self.assertEqual(a["city_count"],1)
        self.assertEqual(c["city_count"],1)
        self.assertFalse(c["movement_actions"][0]["accepted"])
        self.assertEqual(b["city_count"],2)
        self.assertGreater(b["second_city_founded"],b["first_settler_turn"])
        self.assertEqual(b["second_city_yield_ticks"],60-b["second_city_founded"])
        self.assertGreater(b["second_city_t60_production"],0)
        self.assertEqual(b["combined_t60_production"],
                         a["combined_t60_production"]+b["second_city_t60_production"])
        self.assertEqual(b,audit.expansion(path+("FOUND",)))


if __name__=="__main__":
    unittest.main()
