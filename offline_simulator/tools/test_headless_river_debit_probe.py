import json
from pathlib import Path
import unittest

from headless_river_debit_probe import audit, predict, river_surcharge

ROOT=Path(__file__).resolve().parent.parent


class RiverDebitProbeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules=json.loads((ROOT/"runs/headless-native-rules-with-movement.json").read_text())
        cls.raw=json.loads((ROOT/"fixtures/fr2-native-expansion-religion-readback.json").read_text())

    def test_fr2_t2_archive_stays_open_when_route_state_missing(self):
        river={r["stage"]:r["data"] for r in self.raw["logs"]["river"]["rows"]}
        before=river["river_before"]["warrior"]["moves_remaining"]
        observed,=river["river_after"]["units"]
        report=audit(self.rules,terrain="TERRAIN_DESERT",feature="-",before=before,
                     crosses=True,bridge=None,city_endpoint=False,observed_after=observed[4])
        self.assertEqual((report["native_after"],report["terrain_only_after"]), (0,1))
        self.assertEqual(report["conditional_nonbridged_after"],0)
        self.assertIsNone(report["candidate_after"])
        self.assertEqual(report["result"],"unverified_context")
        self.assertFalse(report["exact_nominal_verified"])

    def test_unmodified_flat_crossing_prediction_independent_of_receipt(self):
        self.assertEqual(2,river_surcharge(self.rules))
        args=dict(terrain="TERRAIN_DESERT",feature="-",crosses=True,
                  bridge=False,city_endpoint=False)
        self.assertEqual((3,0),(lambda p:(p.nominal,p.remaining))(predict(self.rules,before=2,**args)))
        self.assertEqual(1,predict(self.rules,before=4,**args).remaining)
        # Explicitly retain the unsupported T13 departure context and bridge case.
        self.assertIsNone(predict(self.rules,before=2,**dict(args,city_endpoint=True)))
        self.assertIsNone(predict(self.rules,before=2,**dict(args,bridge=True)))
        self.assertEqual(1,predict(self.rules,before=2,**dict(args,crosses=False)).remaining)
