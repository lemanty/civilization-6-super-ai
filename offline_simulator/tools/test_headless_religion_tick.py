from fractions import Fraction
import unittest

from headless_religion_tick import (
    ReligionStock, charge_observed_recruitment, observed_offer_reachable, settle_tick,
)


class JapanThreeReligionLedgerTest(unittest.TestCase):
    def test_finish_control_finish_uses_one_off_awards(self):
        start = ReligionStock(8, 4)
        first = settle_tick(start, applied_faith=4, can_earn_prophet=True, recurring_prophet=2, completed_prayer_award=10)
        self.assertEqual(first, ReligionStock(12, 16))
        control = settle_tick(first, applied_faith=Fraction(1556, 256), can_earn_prophet=True, recurring_prophet=2)
        self.assertEqual(control, ReligionStock(Fraction(4628, 256), 18))
        second = settle_tick(control, applied_faith=Fraction(922, 256), can_earn_prophet=True, recurring_prophet=2,
                             completed_prayer_award=10)
        self.assertEqual(second, ReligionStock(Fraction(5550, 256), 30))
        self.assertFalse(observed_offer_reachable(control, cost=30, native_can_recruit=False))
        self.assertFalse(observed_offer_reachable(second, cost=30, native_can_recruit=False))
        self.assertTrue(observed_offer_reachable(second, cost=30, native_can_recruit=True))

    def test_inexact_or_negative_rates_fail_closed(self):
        for invalid in (1.5, -1, True):
            with self.assertRaises(ValueError):
                settle_tick(ReligionStock(0, 0), applied_faith=invalid, can_earn_prophet=True, recurring_prophet=0)

    def test_unavailable_prophet_routes_new_points_to_faith_once(self):
        stock = ReligionStock(5, 9)
        args = dict(applied_faith=Fraction(3, 2), recurring_prophet=2, completed_prayer_award=6)
        blocked = settle_tick(stock, can_earn_prophet=False, **args)
        self.assertEqual(blocked, ReligionStock(Fraction(29, 2), 9))
        following = settle_tick(blocked, can_earn_prophet=False, applied_faith=1, recurring_prophet=2)
        self.assertEqual(following, ReligionStock(Fraction(35, 2), 9))
        self.assertEqual(settle_tick(stock, can_earn_prophet=True, **args),
                         ReligionStock(Fraction(13, 2), 17))
        for unknown in (None, 0, 1, "false"):
            with self.assertRaisesRegex(ValueError, "explicit Prophet earning eligibility"):
                settle_tick(stock, can_earn_prophet=unknown, **args)

    def test_recruitment_charges_points_not_faith(self):
        start = ReligionStock(Fraction(5550, 256), 30)
        with self.assertRaises(ValueError):
            charge_observed_recruitment(start, cost=30, native_can_recruit=True,
                                       unit_spawn_confirmed=False)
        end = charge_observed_recruitment(start, cost=30, native_can_recruit=True,
                                          unit_spawn_confirmed=True)
        self.assertEqual(end, ReligionStock(start.faith, 0))
