import json
from pathlib import Path
import unittest

from headless_faith_ledger import FaithLedger


class NativeFaithTiming(unittest.TestCase):
    def test_archived_holy_site_starts_income_after_completion(self):
        archive = Path(__file__).resolve().parents[1] / "runs/native-jp3-shrine-01.jsonl"
        if not archive.exists():
            self.skipTest("native local archive not bundled")
        states={}
        for line in archive.read_text(encoding="utf-8-sig").splitlines():
            native=json.loads(line).get("native")
            if isinstance(native,dict) and "state" in native:
                row=native["state"]
                turn=int(row["turn"])
                if turn in (12,13,14,15):
                    states[turn]=row
        self.assertEqual([(states[t]["faith"],states[t]["faith_per_turn"]) for t in range(12,16)],
                         [(0,2),(2,2),(4,2),(6,2)])
        ledger=FaithLedger(turn=11)
        for turn in range(12,16):
            row=ledger.settle_tick(turn-1,{"jp3-capital":0},
                     completed_this_tick={"jp3-capital":2000} if turn==12 else None)
            self.assertEqual(row["faith_after_milli"],states[turn]["faith"]*1000)
