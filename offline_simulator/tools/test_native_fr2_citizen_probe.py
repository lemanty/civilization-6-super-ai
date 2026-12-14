from decimal import Decimal
import unittest

from native_fr2_citizen_probe import PLOTS,YIELDS,capture,parse


def fixture(*, science_focus="0"):
    return ";".join(["FR2|1|65536", *(
        f"{y}|{science_focus if y=='SCIENCE' else '0'}|0|2.501953125" for y in YIELDS),
        *(f"{p}|1|2|0|1|0|0" for p in PLOTS)])


class CitizenProbeTest(unittest.TestCase):
    def test_exact_native_rate_and_separate_focus(self):
        out = capture(lambda _:fixture())
        self.assertEqual(out["city_yields"]["SCIENCE"],Decimal("2.501953125"))
        self.assertTrue(out["neutral_focus_verified"])
        self.assertFalse(out["worker_lock_state_verified"])

    def test_unavailable_focus_is_not_neutral(self):
        out = parse(fixture(science_focus="-"))
        self.assertIsNone(out["focus"]["SCIENCE"]["favored"])
        self.assertFalse(out["neutral_focus_verified"])

    def test_active_focus_and_readback_drift(self):
        out = parse(fixture(science_focus="1"))
        self.assertTrue(out["focus"]["SCIENCE"]["favored"])
        values=iter([fixture(),fixture(science_focus="1")])
        with self.assertRaisesRegex(ValueError,"changed"):
            capture(lambda _:next(values))

    def test_wrong_identity_duplicate_plot_and_inconsistent_focus_fail(self):
        for data in (fixture().replace("FR2|1","FR2|2"),
                     fixture().replace("2497|","2496|"),
                     fixture().replace("SCIENCE|0|0","SCIENCE|1|1")):
            with self.assertRaises(ValueError):
                parse(data)

    def test_native_lens_retains_worker_counts_and_empire_science(self):
        data = fixture()+";EMPIRE_SCIENCE|4.125;LENS|READ"+"".join(
            f";{p}|{int(i==0)}|1|{int(i==0)}" for i,p in enumerate(PLOTS))
        out = capture(lambda _:data)
        self.assertEqual(out["empire_science"], Decimal("4.125"))
        self.assertTrue(out["worker_lock_state_verified"])
        self.assertEqual(out["managed_plots"][PLOTS[0]], dict(assigned=1,capacity=1,locked=1))
        with self.assertRaisesRegex(ValueError,"changed"):
            responses = iter([data,data.replace("|1|1|1","|1|1|0")])
            capture(lambda _:next(responses))

    def test_unavailable_or_partial_lens_is_not_an_unlocked_frame(self):
        base = fixture()+";EMPIRE_SCIENCE|-"
        absent = parse(base+";LENS|UNAVAILABLE")
        self.assertIsNone(absent["managed_plots"])
        self.assertFalse(absent["worker_lock_state_verified"])
        partial = parse(base+";LENS|READ;2496|1|1|0")
        self.assertEqual(partial["managed_plots"][2496]["assigned"],1)
        self.assertFalse(partial["worker_lock_state_verified"])

    def test_invalid_lens_counts_and_duplicate_rows_refused(self):
        base = fixture()+";EMPIRE_SCIENCE|3;LENS|READ"
        for bad in ("", ";2496|0|1|1", ";2496|2|1|0", ";2496|0|1|0;2496|0|1|0"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse(base+bad)
