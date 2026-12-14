from decimal import Decimal
import unittest

from native_fr2_growth_probe import as_readback, capture, parse, request

FIRST = "65536|55|34|2|" + "|".join(["0.000000000"]+["-"]*10)
SECOND = "131073|54|38|1|" + "|".join(["0.851562500","1.000000000","85.000000000"]+["-"]*8)
SAMPLE = "17;" + FIRST + ";" + SECOND


class NativeProjection(unittest.TestCase):
    def test_uses_pinned_copy_and_read_only_growth_getters(self):
        lua=request(17)
        self.assertIn("Game.GetCurrentGameTurn()~=17",lua)
        self.assertIn("956426546",lua)
        self.assertIn("GetHappinessGrowthModifier",lua)
        for forbidden in ("RequestOperation","EndTurn","SetFood","SaveGame"):
            self.assertNotIn(forbidden,lua)

    def test_extracts_exact_decimal_without_zero_filling(self):
        a=parse(SAMPLE,17)
        row=a[131073]
        self.assertEqual(row["stock"],Decimal("0.851562500"))
        self.assertIsNone(row["happiness_growth"])
        self.assertIsNone(as_readback(row,turn=17,city_id=131073,gross_food_milli=3000).other_food_credit_milli)

    def test_wrong_roster_drift_and_malformed_number_rejected(self):
        for bad in ("16;"+FIRST+";"+SECOND,"17;"+FIRST+";"+FIRST,
                    SAMPLE.replace("54|38","53|38"),SAMPLE.replace("85.000000000","NaN")):
            with self.assertRaises(ValueError):
                parse(bad,17)
        seq=iter([SAMPLE,SAMPLE.replace("85.000000000","80.000000000")])
        with self.assertRaisesRegex(ValueError,"drift"):
            capture(lambda _:next(seq),17)
