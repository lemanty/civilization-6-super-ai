import unittest
from collections import namedtuple
from headless_visible_site_yields import score_sites

Y = namedtuple("Y","food production")
class VisibleScoreTest(unittest.TestCase):
    def test_hidden_ring_yields_do_not_change_rank(self):
        centers={(0,0):Y(1,2),(3,0):Y(2,1)}
        tiles=[dict(xy=xy) for xy in ((0,0),(1,0),(3,0),(4,0))]
        rates={(1,0):Y(2,2),(4,0):Y(1,2)}
        old=score_sites("axial",centers,tiles,centers,rates)
        self.assertGreater(old[0,0],old[3,0])
        rates[2,0]=Y(50,50)
        self.assertEqual(score_sites("axial",centers,tiles,centers,rates),old)
        self.assertGreater(score_sites("axial",centers,tiles+[dict(xy=(2,0))],centers,rates)[3,0],
                           old[3,0])
        with self.assertRaises(ValueError):
            score_sites("axial",[(2,0)],tiles,centers,rates)
