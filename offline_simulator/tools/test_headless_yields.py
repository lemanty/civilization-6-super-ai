import unittest
from headless_yields import evaluate_plot, YIELDS


def fixture():
    def rows(kind, first, key, amount):
        return [{kind+"Type": first, "YieldType": "YIELD_"+key, "YieldChange": amount}]
    return {"tables": {
        "Yields": [{"YieldType": y} for y in YIELDS],
        "Terrain_YieldChanges": rows("Terrain", "T", "FOOD", 2),
        "Feature_YieldChanges": rows("Feature", "F", "FOOD", -1),
        "Resource_YieldChanges": rows("Resource", "R", "CULTURE", 1),
        "Improvement_YieldChanges": rows("Improvement", "I", "PRODUCTION", 3),
    }}


class PlotYieldsTest(unittest.TestCase):
    def setUp(self):
        self.plot=dict(terrain="T",feature="F",resource="R",improvement="I",improvement_pillaged=False,plot_id="P")
        self.context=dict(governor="Gov",era="Era",promotions=["Promotion"],policies=[],dedications=["Dedication"])
        self.fact=dict(kind="promotion",id="Promotion",plot_id="P",evidence="same plot and active promotion measured",
                       requires=dict(promotions=["Promotion"],era="Era"),yield_deltas={"YIELD_GOLD":1.5})

    def test_additive_four_layers_and_explicit_observation(self):
        r=evaluate_plot(fixture(),self.plot,context=self.context,observed_effects=[self.fact])
        self.assertEqual(dict(zip(YIELDS,(1,3,1.5,0,1,0))),r["yields"])
        self.assertEqual("approximation",r["status"])
        self.assertFalse(r["native_evidence_validated"])
        self.assertEqual("same plot and active promotion measured",r["provenance"][-1]["evidence"])
        self.assertIn(("dedication","active_effect_not_modeled"),[(d["kind"],d["reason"]) for d in r["unresolved"]])

    def test_pillage_and_exact_scope_fail_closed(self):
        self.plot["improvement_pillaged"]=True
        self.context["promotions"].append("Unexpected")
        r=evaluate_plot(fixture(),self.plot,context=self.context,observed_effects=[self.fact])
        self.assertEqual(0,r["yields"]["YIELD_GOLD"])
        self.assertEqual(0,r["yields"]["YIELD_PRODUCTION"])
        self.assertIn("missing_provenance_or_context_mismatch",[d["reason"] for d in r["unresolved"]])

    def test_conflicts_dont_double_count(self):
        r=evaluate_plot(fixture(),self.plot,context=self.context,observed_effects=[self.fact,self.fact])
        self.assertEqual(0,r["yields"]["YIELD_GOLD"])

    def test_missing_or_duplicate_terrain_is_unavailable(self):
        c=fixture()
        c["tables"]["Terrain_YieldChanges"]*=2
        self.assertIsNone(evaluate_plot(c,self.plot)["yields"])
        self.assertEqual("unavailable",evaluate_plot(fixture(),{"terrain":"unknown"})["status"])

    def test_known_no_row_differs_from_absent_identity(self):
        c=fixture()
        c["tables"]["Terrains"]=[{"TerrainType":"T0"}]
        r=evaluate_plot(c,dict(terrain="T0",feature=None))
        self.assertEqual(0,r["yields"]["YIELD_FOOD"])
        self.assertNotIn("feature",[d["kind"] for d in r["unresolved"]])
        self.assertIn("resource",[d["kind"] for d in r["unresolved"]])
