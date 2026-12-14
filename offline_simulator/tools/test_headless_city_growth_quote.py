import unittest

from headless_city_growth_quote import food_quote


class GrowthQuoteTest(unittest.TestCase):
    def test_native_samples_and_gaps(self):
        q = dict(base=15,multiplier=8,exponent="1.5",cost_percent=50)
        self.assertEqual([food_quote(p, **q) for p in [1,2,3,6]],[7,12,16,33])
        self.assertEqual([food_quote(p, **q) for p in [4,5]],[22,27])
        with self.assertRaises(ValueError):
            food_quote(0, **q)
        with self.assertRaises(ValueError):
            food_quote(2, **dict(q,cost_percent=100))
