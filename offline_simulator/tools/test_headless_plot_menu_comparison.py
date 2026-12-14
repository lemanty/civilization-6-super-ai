import unittest
from headless_plot_menu_comparison import compare


class PlotMenuComparison(unittest.TestCase):
    def setUp(self):
        self.frame=dict(map_sha256="a"*64,profile_sha256="b"*64,start_sha256="c"*64,
                        action_prefix_sha256="d"*64,turn=5,player=0,city_id="c1",city_center=(0,0))
        common=dict(self.frame,phase="local_player_pre_action")
        self.native=dict(common,mode="ordinary_plot_purchase",treasury=25,
                         targets=[dict(xy=(1,0),cost=25),dict(xy=(2,0),cost=30),
                                  dict(xy=(3,0),cost=25),dict(xy=(4,0),cost=14)])
        self.model=dict(common,treasury=30,
                        menu=[dict(xy=(2,0),cost=30),dict(xy=(4,0),cost=15),dict(xy=(1,1),cost=25)])

    def test_distinguishes_all_candidate_and_price_differences(self):
        got=compare(self.native,self.model,self.frame)
        self.assertEqual(got["listed_native"],((1,0),(2,0),(3,0),(4,0)))
        self.assertEqual(got["affordable_native"],((1,0),(3,0),(4,0)))
        self.assertEqual(got["affordable_native_not_modeled"],((1,0),(3,0)))
        self.assertEqual(got["model_not_native_listed"],((1,1),))
        self.assertEqual(got["model_listed_but_native_unaffordable"],((2,0),))
        self.assertEqual(got["quote_delta_milli"],{(4,0):1000})
        self.assertEqual(got["treasury_delta_milli"],5000)

    def test_empty_menu_only_when_explicit(self):
        self.assertEqual(compare(dict(self.native,targets=[]),self.model,self.frame)["listed_native"],())
        with self.assertRaisesRegex(ValueError,"not a verified empty list"):
            compare(dict(self.native,targets=None),self.model,self.frame)

    def test_rejects_different_action_history_or_filtered_mode(self):
        for changed in (dict(action_prefix_sha256="e"*64),dict(mode="district_placement"),
                        dict(phase="after_purchase"),dict(city_center=(1,0))):
            with self.assertRaisesRegex(ValueError,"same ordinary pre-action"):
                compare(dict(self.native,**changed),self.model,self.frame)
        with self.assertRaisesRegex(ValueError,"native quote"):
            compare(dict(self.native,targets=[dict(xy=(1,0))]),self.model,self.frame)
