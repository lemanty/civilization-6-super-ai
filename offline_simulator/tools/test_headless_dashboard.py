import unittest
from html.parser import HTMLParser

from headless_dashboard import chart, render
from headless_robust_sweep import report


class DashboardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sweep=report()

    def test_actual_sweep_and_no_false_campaign(self):
        page=render(self.sweep)
        for key in ("ranked_combos","unique_weight_configurations","unique_snapshots"):
            self.assertIn(str(self.sweep[key]),page)
        self.assertIn("合成模拟",page)
        self.assertIn("不显示 60 回合数据",page)
        self.assertNotIn("<script",page)
        HTMLParser().feed(page)

    def test_campaign_charts_escaped_and_native_disallowed(self):
        from headless_campaign import demo, campaign
        initial,projects,_=demo()
        r=campaign(initial,projects,60,"fixed-baseline",trace=True)
        r["policy"]='<script>alert(1)</script>'
        c=dict(schema="civ6-headless-campaign-report-v1",simulation_only=True,
               end_turn=60,simulations=[r])
        page=render(self.sweep,c)
        self.assertIn("&lt;script&gt;",page)
        self.assertNotIn("<script",page)
        self.assertEqual(2,page.count("<svg"))
        c["simulation_only"]=False
        with self.assertRaises(ValueError):
            render(self.sweep,c)

    def test_missing_chart_does_not_impute(self):
        self.assertNotIn("<svg",chart([{"policy":"test","trajectory":[{"turn":1}]}],("gold_stock",),"金币"))

if __name__=="__main__":
    unittest.main()
