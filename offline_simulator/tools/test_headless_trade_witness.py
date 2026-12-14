from dataclasses import replace
from fractions import Fraction
import unittest

from headless_trade_witness import Route, credits


class TestTradeLedger(unittest.TestCase):
    def setUp(self):
        self.route = Route(7, 10, 10, 20, 0, 19, 20, 22, 1, 0, True,
                           (1, 2, Fraction(3, 2), 0, 0, 0))

    def test_only_observed_turns_credit_origin(self):
        self.assertEqual(credits(19, (self.route,)), {})
        self.assertEqual(credits(20, (self.route,))[10]["gold"], Fraction(3, 2))
        self.assertEqual(credits(22, (self.route,))[10]["production"], 2)
        self.assertEqual(credits(23, (self.route,)), {})

    def test_transfer_requires_evidence_and_credits_new_origin(self):
        with self.assertRaises(ValueError):
            replace(self.route, origin_city=30)
        moved = replace(self.route, origin_city=30, transfer_verified=True)
        self.assertEqual(set(credits(20, (moved,))), {30})

    def test_reject_unverified_duplicate_or_no_capacity(self):
        with self.assertRaises(ValueError):
            replace(self.route, legal_verified=False)
        with self.assertRaises(ValueError):
            replace(self.route, active_before=1)
        with self.assertRaises(ValueError):
            credits(20, (self.route, self.route))
