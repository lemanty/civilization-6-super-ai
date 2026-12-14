import copy
from fractions import Fraction
import json
from pathlib import Path
import unittest

from headless_jp3_era_purchase_replay import listed_for_faith, replay


class JP3EraPurchaseTest(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads((Path(__file__).resolve().parents[1] / "runs" /
                              "native-jp3-era-purchase-20261209.json").read_text(encoding="utf-8"))

    def test_single_native_dark_age_and_actual_faith_debit(self):
        report = replay(self.doc)
        self.assertTrue(report["matched"])
        self.assertEqual(report["age"], "dark")
        self.assertEqual(report["faith_remaining"], Fraction(1521, 64))
        self.assertTrue(report["new_builder"])
        self.assertFalse(report["training_labels"])

    def test_quote_is_not_permission(self):
        self.doc["before_purchase"]["can_purchase"] = False
        with self.assertRaisesRegex(ValueError, "native action gate"):
            replay(self.doc)

    def test_price_hint_is_not_a_completed_transaction(self):
        other = copy.deepcopy(self.doc)
        other["after_purchase"]["builders"] = []
        self.assertFalse(replay(other)["matched"])
        other = copy.deepcopy(self.doc)
        other["after_purchase"]["faith"] = "73.765625"
        self.assertFalse(replay(other)["matched"])

    def test_different_profile_cannot_reuse_offer(self):
        self.doc["dramatic_ages"] = True
        with self.assertRaisesRegex(ValueError, "calibration branch"):
            replay(self.doc)

    def test_command_success_does_not_expose_hidden_ui_action(self):
        report = replay(self.doc)
        self.assertTrue(report["new_builder"])
        self.assertEqual(report["passes_faith_menu_currency_gate"],
                         {"builder": False, "settler": False, "missionary": True})
        self.assertFalse(listed_for_faith(default_yield="YIELD_FAITH",
                                         city_enabled=False, display_gate=False))
        self.assertTrue(listed_for_faith(default_yield="YIELD_GOLD",
                                        city_enabled=True, display_gate=True))
