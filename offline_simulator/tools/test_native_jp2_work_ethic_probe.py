from decimal import Decimal
import unittest

from native_jp2_work_ethic_probe import capture, parse, request


def fixture(turn=61, production="-"):
    return str(turn)+"|1;"+";".join(
        f"{65536+i}|{2300+i}|2|1|0|1|{int(i<3)}|0|{production}|8|0"
        for i in range(8))


class TestJP2WorkEthicProbe(unittest.TestCase):
    def test_zero_and_missing_separate(self):
        data = parse(fixture(), "t61_pre_envoy")
        self.assertTrue(data["scripture_policy_active"])
        self.assertFalse(data["phase_label_proven_by_game"])
        site = data["sites_by_plot"][2300]
        self.assertEqual(site["adjacency_faith"], Decimal(8))
        self.assertEqual(site["adjacency_production"], Decimal(0))
        self.assertIsNone(site["ordinary_production"])
        self.assertTrue(site["work_ethic"])

    def test_match_and_stable_reads(self):
        source = fixture(production="8")
        data = capture(lambda _:source, "t61_post_envoy")
        self.assertEqual(data["sites_by_plot"][2300]["ordinary_production"], Decimal(8))
        records = iter((source,fixture(production="7")))
        with self.assertRaisesRegex(ValueError, "drifted"):
            capture(lambda _:next(records), "t61_post_envoy")
        with self.assertRaisesRegex(ValueError, "turn"):
            parse(source, "t60")

    def test_identity_and_geometry(self):
        source = fixture()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            parse(source.replace("|2307|","|2306|"), "t61_pre_envoy")
        with self.assertRaisesRegex(ValueError, "geometry"):
            parse(source.replace("|1|0|-|8|0","|0|0|-|8|0"), "t61_pre_envoy")
        lua = request("t60")
        self.assertIn("POLICY_SCRIPTURE", lua)
        for method in ("GetYield", "GetAdjacencyYield"):
            self.assertIn(method+"(faith)",lua)
            self.assertIn(method+"(prod)",lua)
        for operation in ("RequestOperation", "EndTurn", "LoadGame", "SaveGame"):
            self.assertNotIn(operation,lua)
