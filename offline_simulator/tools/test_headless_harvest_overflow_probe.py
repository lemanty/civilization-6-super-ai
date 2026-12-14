import unittest

from headless_harvest_overflow_probe import candidates, compare


class HarvestOverflowProbeTest(unittest.TestCase):
    def check(self, **changes):
        options=dict(boosted_credit=12, unmodified_credit=8, next_item_unboosted=True,
                     before_regular_yield=True, one_completion=True, only_colonization=True,
                     boosted_end_turn="normal",control_end_turn="normal")
        return compare(20,12,**(options | changes))

    def test_models_separate_on_unrounded_inputs(self):
        out={"boost_leaks":18,"full_bonus_removed":8,"remaining_normalized":12}
        self.assertEqual(candidates(20,12),out)
        for model, observed in out.items():
            self.assertEqual(self.check(boosted_credit=observed)["matching_candidate"],model)

    def test_control_or_no_match_never_assign_a_rule(self):
        self.assertEqual(self.check(unmodified_credit=0)["status"],"control_mismatch")
        self.assertEqual(self.check(boosted_credit=0)["status"],"none_match")
        self.assertIsNone(self.check(boosted_credit=0)["matching_candidate"])

    def test_reject_rounding_phase_and_modifier_ambiguities(self):
        for raw, remaining in ((21,12),(20,11),(20,20),(20,0),(True,1)):
            with self.assertRaises(ValueError):
                candidates(raw,remaining)
        for field in ("before_regular_yield","next_item_unboosted","one_completion","only_colonization"):
            with self.assertRaises(ValueError):
                self.check(**{field:False})

    def test_forced_or_unknown_turn_advance_cannot_supply_an_overflow_rule(self):
        for arm in ("boosted_end_turn","control_end_turn"):
            for mode in ("forced",None,"unknown"):
                with self.subTest(arm=arm,mode=mode):
                    with self.assertRaisesRegex(ValueError,"normal End Turn"):
                        self.check(**{arm:mode})
