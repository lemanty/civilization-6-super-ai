from dataclasses import replace
from fractions import Fraction
import unittest

import headless_opening as sim
from headless_harvest_settlement import HarvestReceipt, settle_harvest


class HarvestSettlementTest(unittest.TestCase):
    def setUp(self):
        self.start=replace(sim.snapshot(sim.demo_snapshot()), builder_charges=2)
        self.receipt=HarvestReceipt(self.start, "a", Fraction(5,2), Fraction(3), sim.Yield(1000,1000,0))

    def test_credit_and_plot_change_are_same_turn_with_one_charge(self):
        end=settle_harvest(self.start,self.receipt)
        self.assertEqual((end.turn,end.treasury,end.population),
                         (self.start.turn,self.start.treasury,self.start.population))
        self.assertEqual((end.food-self.start.food,end.production-self.start.production,end.builder_charges),
                         (2500,3000,1))
        self.assertEqual(next(t for t in end.tiles if t.id=="a").current_yield,self.receipt.post_plot_yields)
        with self.assertRaisesRegex(ValueError,"receipt does not match"):
            settle_harvest(end,self.receipt)

    def test_no_accounting_through_growth_or_queue_completion(self):
        for food,production in [(15,0),(0,self.start.project_cost//1000),(Fraction(1,256),0),(0,0)]:
            with self.subTest(food=food,production=production), self.assertRaises(ValueError):
                settle_harvest(self.start,replace(self.receipt,food=food,production=production))
        self.assertEqual(self.start.builder_charges,2)

    def test_wrong_map_state_or_unowned_or_missing_charge(self):
        with self.assertRaises(ValueError):
            settle_harvest(replace(self.start,map_id="other"),self.receipt)
        with self.assertRaises(ValueError):
            settle_harvest(self.start,replace(self.receipt,plot_id="c"))
        empty=replace(self.start,builder_charges=0)
        with self.assertRaises(ValueError):
            settle_harvest(empty,replace(self.receipt,expected=empty))

    def test_final_charge_credits_yield_and_leaves_zero_charges(self):
        last = replace(self.start, builder_charges=1)
        end = settle_harvest(last, replace(self.receipt, expected=last))
        self.assertEqual((end.food-last.food, end.builder_charges), (2500, 0))
