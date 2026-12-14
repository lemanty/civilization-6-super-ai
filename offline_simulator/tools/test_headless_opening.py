import copy
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import headless_opening as sim


class HeadlessOpening(unittest.TestCase):
    def setUp(self):
        self.data=sim.demo_snapshot()
        self.start=sim.snapshot(self.data)

    def test_purchases_charge_once_and_are_not_repeatable(self):
        state,action=sim.step(self.start,"buy_builder")
        self.assertEqual((action["gold_spent"],state.treasury,state.builder_charges),(100,1000,3))
        self.assertNotIn("buy_builder",sim.legal_actions(state))
        next_state,action=sim.step(state,"improve:a")
        self.assertEqual((action["gold_spent"],next_state.builder_charges),(0,2))
        self.assertNotIn("improve:a",sim.legal_actions(next_state))
        self.assertEqual(self.start.builder_charges,0)  # initial state is unchanged
        state,action=sim.step(self.start,"buy_tile:c")
        self.assertEqual((action["gold_spent"],action["gold_stock"]),(25,77))
        self.assertIn("c",action["worked"])
        self.assertNotIn("buy_tile:c",sim.legal_actions(state))

    def test_no_spend_on_insufficient_money_unsafe_or_unsupported(self):
        state=replace(self.start,treasury=0)
        self.assertEqual(sim.legal_actions(state),("hold",))
        with self.assertRaisesRegex(ValueError,"illegal"):
            sim.step(state,"buy_tile:c")
        changed=copy.deepcopy(self.data)
        changed["tiles"][-1]["safe"]=False
        self.assertNotIn("buy_tile:c",sim.legal_actions(sim.snapshot(changed)))
        with self.assertRaisesRegex(ValueError,"illegal"):
            sim.step(self.start,"attack_opening_enemy")

    def test_hand_computed_growth_and_production(self):
        row=copy.deepcopy(self.data)
        row["growth_thresholds"]["2"]=2
        row["project"]["production_cost"]=8
        state=sim.snapshot(row)
        state,first=sim.step(state,"hold")
        self.assertEqual((first["food_stock"],first["production_stock"],state.population),(1,4,2))
        state,second=sim.step(state,"hold")
        self.assertEqual((second["food_stock"],second["production_stock"],state.population),(0,8,3))
        self.assertEqual(second["project_completed_turn"],7)
        _,third=sim.step(state,"hold")
        self.assertEqual(third["project_completed_turn"],7)

    def test_food_stock_ledger_distinguishes_growth_cost_and_deficit_floor(self):
        row=copy.deepcopy(self.data)
        row["growth_thresholds"]["2"]=2
        start=replace(sim.snapshot(row),food=1500)

        class HalfGrowth:
            def growth(self, city, surplus):
                return surplus//2

            def production(self, city, production):
                return production

        # 1.5 in storage + .5 from the housing-style rate = 2, then growth consumes 2.
        _, grown=sim.step(start,"hold",rate_rules=HalfGrowth())
        self.assertEqual(grown["net_food_before_growth"],1)
        self.assertEqual(grown["food_stock_ledger"],dict(
            before=1.5,applied_growth=.5,floor_correction=0,population_growth_cost=2))
        self.assertEqual((grown["population"],grown["food_stock"]),(3,0))

        # An unworked capital has a shortage; the floor prevents negative stock.
        _, deficit=sim.step(replace(start,food=250),"hold",worked_override=[])
        ledger=deficit["food_stock_ledger"]
        self.assertEqual(ledger["population_growth_cost"],0)
        self.assertLess(ledger["applied_growth"],0)
        self.assertGreater(ledger["floor_correction"],0)
        self.assertEqual(ledger["before"]+ledger["applied_growth"]+
                         ledger["floor_correction"],deficit["food_stock"])

    def test_exact_replay_and_no_fake_coverage(self):
        a=sim.rollout(self.start,"builder_first",6)
        self.assertEqual(a,sim.rollout(sim.snapshot(copy.deepcopy(self.data)),"builder_first",6))
        self.assertEqual(a["events"][0]["action"],"buy_builder")
        b=sim.rollout(self.start,"tile_first",6)
        self.assertEqual(b["events"][0]["action"],"buy_tile:c")
        self.assertEqual(b["events"][1]["action"],"hold")
        with self.assertRaisesRegex(ValueError,"turns"):
            sim.rollout(self.start,"hold",26)

    def test_captured_shape_and_invalid_input(self):
        row=copy.deepcopy(self.data)
        row.update(source="captured",map_id="1/2",parent_sha256="c"*64)
        self.assertEqual(sim.snapshot(row).parent_sha256,"c"*64)
        for patch,error in [
            (lambda x:x.update(source="game"),"snapshot source"),
            (lambda x:x.update(parent_sha256=None),"parent_sha256"),
            (lambda x:x["tiles"][-1].update(visible=False),"visible"),
            (lambda x:x["city"].update(gold_stock=-5),"invalid amount"),
            (lambda x:x["city"].update(gold_stock=5.0001),"decimal"),
            (lambda x:x["tiles"][-1].update(id="a"),"duplicate"),
            (lambda x:x["tiles"][-1].update(gold_cost=None),"positive observed price"),
        ]:
            wrong=copy.deepcopy(row)
            patch(wrong)
            with self.assertRaisesRegex(ValueError,error):
                sim.snapshot(wrong)

    def test_cli_never_marks_native_results(self):
        def cli(*flags):
            return subprocess.run([sys.executable,"-B",sim.__file__,*flags],
                                  capture_output=True,text=True,check=False)
        ok=cli("--demo","--turns","6","--summary-only")
        self.assertEqual(ok.returncode,0,ok.stderr)
        result=json.loads(ok.stdout)
        self.assertTrue(result["simulation_only"])
        self.assertFalse(result["native_evidence_validated"])
        self.assertEqual(len(result["policies"]),3)
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"snapshot.json"
            p.write_text(json.dumps(self.data),encoding="utf8")
            self.assertEqual(cli(str(p),"--turns","6","--summary-only").stdout,ok.stdout)
            p.write_text('{"source":"game","version":2}',encoding="utf8")
            self.assertEqual(cli(str(p)).returncode,2)


if __name__=="__main__":
    unittest.main()
