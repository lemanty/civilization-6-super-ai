from dataclasses import replace
import unittest

from headless_district_quote_replay import (QuoteFrame, RefreshBranch, discount_boundary_pair,
                                            discount_refresh_forks, lock_pair, sixty_percent_quote_check)


class DistrictQuoteReplayTest(unittest.TestCase):
    def setUp(self):
        self.before = QuoteFrame(25, "target", "DISTRICT_HOLY_SITE", frozenset({"astrology"}),
                                 frozenset({"first"}), 2, 1, 2, 37)
        self.after = replace(self.before, turn=26, completed_eligible=3)

    def test_single_other_city_completion_can_detect_immediate_quote_change(self):
        actual = discount_boundary_pair(self.before, replace(self.after, available_cost=22))
        self.assertEqual(actual["observed"], "lower_quote_at_completion")
        self.assertFalse(actual["infers_discount_percent"])

    def test_no_change_is_a_separate_result_not_proof_of_refresh(self):
        self.assertEqual(discount_boundary_pair(self.before, self.after)["observed"],
                         "same_quote_at_completion")

    def test_mixed_and_nonboundary_pairs_do_not_count(self):
        for change in (dict(placed_same_type=2), dict(eligible_type_count=3), dict(city="other"),
                       dict(completed_eligible=4), dict(available_cost=None), dict(locked_cost=26, locked_plot=101),
                       dict(techs=frozenset({"astrology", "mining"})), dict(turn=28)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                discount_boundary_pair(self.before, replace(self.after, **change))
        before = replace(self.before, placed_same_type=0)
        with self.assertRaisesRegex(ValueError, "does not cross"):
            discount_boundary_pair(before, replace(self.after, placed_same_type=0))

    def test_display_ratio_reports_rounding_without_assuming_native_formula(self):
        before = replace(self.before,available_cost=40)
        for observed,status in ((24,"matches_exact_display_ratio"),(23,"outside_display_ratio")):
            r=sixty_percent_quote_check(before,replace(self.after,available_cost=observed))
            self.assertEqual((r["low"],r["high"],r["status"],r["proves_native_formula"]),
                             (24,24,status,False))
        for observed in (22,23):
            r=sixty_percent_quote_check(self.before,replace(self.after,available_cost=observed))
            self.assertEqual((r["low"],r["high"],r["status"]),(22,23,"fits_display_rounding_interval"))

    def test_locked_quote_is_independent_of_available_quote(self):
        before = replace(self.before, available_cost=None, locked_cost=29, locked_plot=101)
        after = replace(before, turn=26, techs=before.techs | {"mining"})
        self.assertTrue(lock_pair(before, after)["locked_quote_unchanged"])
        self.assertFalse(lock_pair(before, replace(after, locked_cost=31))["locked_quote_unchanged"])
        with self.assertRaises(ValueError):
            lock_pair(before, replace(after, completed_eligible=3))
        with self.assertRaises(ValueError):
            lock_pair(before, replace(after, locked_plot=102))

    def refresh_fixture(self):
        before = RefreshBranch(self.before, "before", 3,
                               frozenset({"DISTRICT_HOLY_SITE","DISTRICT_CAMPUS"}), "same", "action")
        after = replace(before, quote=self.after, parent_snapshot="common")
        wait = replace(after, quote=replace(self.after, turn=27))
        found = replace(wait, city_count=4, quote=replace(wait.quote, available_cost=22))
        unlock = replace(wait, quote=replace(wait.quote, available_cost=23,
                                             techs=wait.quote.techs | {"mining"}))
        return before, after, wait, found, unlock

    def test_founding_fork_reports_price_difference_without_inference(self):
        row = discount_refresh_forks(*self.refresh_fixture())
        self.assertEqual((row["wait_delta_from_post_completion"], row["founding_delta_vs_wait"],
                          row["unlock_delta_vs_wait"]), (0,-15,-14))
        self.assertIsNone(row["inferred_native_rule"])

    def test_founding_with_tech_unlock_or_different_parent_is_not_a_control(self):
        before, after, wait, found, unlock = self.refresh_fixture()
        for f in (replace(found, quote=replace(found.quote, techs=unlock.quote.techs)),
                  replace(found, parent_snapshot="different"),
                  replace(found, phase="closing"),
                  replace(found, city_count=3),
                  replace(found, quote=replace(found.quote, completed_eligible=4))):
            with self.subTest(f=f), self.assertRaises(ValueError):
                discount_refresh_forks(before, after, wait, f, unlock)
