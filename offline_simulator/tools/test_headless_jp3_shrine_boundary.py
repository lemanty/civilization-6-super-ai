"""Check the faith timing and production quote against projected JP3 archives."""
import json
from pathlib import Path
import unittest

from headless_faith_ledger import FaithLedger
from headless_native_effects import _one


class ShrineBoundaryNative(unittest.TestCase):
    def test_early_shrine_cost_and_faith_posting(self):
        root=Path(__file__).resolve().parents[1]
        capture=json.loads((root/"fixtures/jp3-shrine-boundary-readback.json").read_text())
        tables=json.loads((root/"runs/headless-native-rules-with-movement.json").read_text())["tables"]
        shrine=_one(tables,"Buildings",BuildingType="BUILDING_SHRINE")
        faith=_one(tables,"Building_YieldChanges",BuildingType="BUILDING_SHRINE",YieldType="YIELD_FAITH")["YieldChange"]
        speed=_one(tables,"GameSpeeds",GameSpeedType="GAMESPEED_ONLINE")["CostMultiplier"]
        shrine_trace=capture["native-jp3-shrine-01.jsonl"]["rows"]
        self.assertEqual({int(r["detail"].split("|")[0]) for r in shrine_trace},
                         {shrine["Cost"]*speed//100})
        self.assertEqual(shrine_trace[-1]["detail"],"35|31|false")
        prayer_trace=capture["native-jp3-prayers-01.jsonl"]["rows"]
        readback={r["turn"]:r for r in shrine_trace + prayer_trace}
        self.assertEqual(readback[16]["detail"].split("|")[3],"true")
        self.assertEqual(readback[16]["faith_per_turn"]-readback[15]["faith_per_turn"],faith)
        ledger=FaithLedger(turn=11)
        for finish in range(12,18):
            boundary=ledger.settle_tick(finish-1,{"capital":faith*1000 if finish>=17 else 0},
                           completed_this_tick={"capital":2000} if finish==12 else None)
            self.assertEqual(boundary["faith_after_milli"],readback[finish]["faith"]*1000)
        after=capture["native-jp3-prayers-control-01.jsonl"]["rows"]
        self.assertEqual((after[0]["queue"],after[1]["queue"]), (0,0))
        self.assertEqual(after[1]["prophet_points"]-after[0]["prophet_points"],2)
