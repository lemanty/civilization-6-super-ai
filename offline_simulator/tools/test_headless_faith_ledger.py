import unittest

from headless_faith_ledger import FaithLedger


class FaithLedgerTest(unittest.TestCase):
    def test_first_credit_is_after_completion_tick(self):
        ledger = FaithLedger(turn=8, faith_stock_milli=125)
        built = ledger.settle_tick(8, {"capital": 250, "child": 0},
                                  completed_this_tick={"child": 1250})
        self.assertEqual(built["city_faith_milli"], {"capital": 250, "child": 0})
        self.assertEqual((built["turn"], built["faith_income_milli"], built["faith_after_milli"]),
                         (9, 250, 375))
        next_tick = ledger.settle_tick(9, {"capital": 750, "child": 500})
        self.assertEqual(next_tick["district_faith_milli"], {"capital": 0, "child": 1250})
        self.assertEqual(next_tick["city_faith_milli"], {"capital": 750, "child": 1750})
        self.assertEqual((next_tick["faith_before_milli"], next_tick["faith_after_milli"]),
                         (375, 2875))

    def test_rejected_ticks_do_not_change_state(self):
        ledger = FaithLedger()
        ledger.settle_tick(1, {"A": 0}, completed_this_tick={"A": 0})
        before = ledger.report()
        for turn, base, built in (
            (1, {"A": 0}, {}),
            (3, {"A": 0}, {}),
            (2, {}, {}),
            (2, {"A": 1000}, {"B": 1000}),
            (2, {"A": 1000}, {"A": 2000}),
            (2, {"A": -1}, {}),
            (2, {"A": 0, "B": 0}, {"B": 0.5}),
            (2, {"A": False}, {}),
        ):
            with self.subTest(turn=turn, base=base, built=built):
                with self.assertRaises(ValueError):
                    ledger.settle_tick(turn, base, completed_this_tick=built)
                self.assertEqual(ledger.report(), before)
        self.assertEqual(ledger.settle_tick(2, {"A": 50, "B": 25})["faith_after_milli"], 75)

    def test_zero_completion_and_disconnected_output(self):
        ledger = FaithLedger()
        receipt = ledger.settle_tick(1, {"A": 0}, completed_this_tick={"A": 0})
        receipt["completed_this_tick"]["A"] = 1000
        status = ledger.report()
        status["completed_holy_sites_milli"]["A"] = 2000
        self.assertEqual(ledger.settle_tick(2, {"A": 0})["faith_income_milli"], 0)

    def test_base_prophet_points_use_district_count_not_faith_adjacency(self):
        ledger = FaithLedger(turn=11, base_prophet_per_site_milli=1000)
        for turn, completion, expected in (
            (11, {"A": 0}, (0, 0, {"A": 0, "B": 0})),
            (12, {"B": 9000}, (0, 1000, {"A": 1000, "B": 0})),
            (13, {}, (1000, 3000, {"A": 1000, "B": 1000})),
        ):
            row = ledger.settle_tick(turn, {"A": 1000, "B": 0},
                                     completed_this_tick=completion)
            points = row["holy_site_base_prophet_points"]
            self.assertEqual((points["before_milli"], points["after_milli"],
                              points["applied_milli_by_city"]), expected)
        before = ledger.report()
        with self.assertRaises(ValueError):
            ledger.settle_tick(14, {"A": 0, "B": 0}, completed_this_tick={"B": 1000})
        self.assertEqual(ledger.report(), before)

    def test_no_prophet_point_estimate_when_rate_is_unspecified(self):
        ledger = FaithLedger()
        row = ledger.settle_tick(1, {"A": 0}, completed_this_tick={"A": 0})
        self.assertNotIn("holy_site_base_prophet_points", row)
        self.assertNotIn("holy_site_base_prophet_points_milli", ledger.report())

    def test_adjacency_update_is_current_and_does_not_change_prophet_count(self):
        ledger=FaithLedger(base_prophet_per_site_milli=1000)
        ledger.settle_tick(1, {"A":0, "B":0}, completed_this_tick={"A":2000})
        row=ledger.settle_tick(2, {"A":0, "B":0}, current_adjacency_updates={"A":3000},
                               completed_this_tick={"B":9000})
        self.assertEqual(row["district_faith_milli"],{"A":3000,"B":0})
        self.assertEqual(row["holy_site_base_prophet_points"]["applied_milli_by_city"],
                         {"A":1000,"B":0})
        row=ledger.settle_tick(3, {"A":0,"B":0},current_adjacency_updates={"A":0})
        self.assertEqual(row["district_faith_milli"],{"A":0,"B":9000})
        self.assertEqual(row["holy_site_base_prophet_points"]["applied_milli_by_city"],
                         {"A":1000,"B":1000})

    def test_adjacency_cannot_apply_to_unknown_site_or_completion_tick(self):
        ledger=FaithLedger()
        before=ledger.report()
        with self.assertRaisesRegex(ValueError, "previously completed"):
            ledger.settle_tick(1, {"A":0}, completed_this_tick={"A":2000},
                               current_adjacency_updates={"A":4000})
        self.assertEqual(ledger.report(),before)
