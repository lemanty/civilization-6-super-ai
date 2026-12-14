import os
from pathlib import Path
import unittest

from headless_holy_site_placement import Rules, holy_site_adjacency, holy_site_options, read_holy_site_rules
from headless_unit_env import adjacent

G="TERRAIN_GRASS"
M="TERRAIN_GRASS_MOUNTAIN"
F="FEATURE_FOREST"
N="FEATURE_PAMUKKALE"
D="DISTRICT_CITY_CENTER"
S="DISTRICT_HOLY_SITE"
P="DISTRICT_GOVERNMENT"
L="RESOURCE_LEY_LINE"


def facts(terrain=G, feature=None, resource=None, district=None, city_id=None, visible=True):
    return dict(terrain=terrain,feature=feature,resource=resource,district=district,
                city_id=city_id,visible=visible)


class PlacementTest(unittest.TestCase):
    def setUp(self):
        self.rules = Rules({G},{G,M},{N},{F,N},{D,S,P},{L},{L},
                            (("terrain",M,1,1),("feature",F,2,1),("other_district",1,2,1),
                             ("district",P,1,1),("wonder",1,1,2),("feature",N,1,1),
                             ("ley_line",True,1,2)),1,3,54)

    def test_adjacency_merges_catalog_categories_and_japan_replaces_minor(self):
        tiles = [facts(M,N),facts(feature=F),facts(feature=F),facts(district=D),
                 facts(district=P),facts(resource=L)]
        self.assertEqual(holy_site_adjacency(self.rules,tiles),9)
        self.assertEqual(holy_site_adjacency(self.rules,tiles,japanese=True),10)
        with self.assertRaisesRegex(ValueError,"visible"):
            holy_site_adjacency(self.rules,[dict(tiles[0],visible=False),*tiles[1:]])

    def test_owned_bare_legal_plot_with_complete_sight_only(self):
        at=(4,4)
        ring={adjacent(at,"odd-r",i):facts(M) for i in range(6)}
        center=next(iter(ring))
        ring[center]=facts(district=D,city_id="a")
        tiles={**ring,at:facts(city_id="a")}
        opts=dict(city_id="a",center=center,population=1,specialty_used=0,techs={"TECH_ASTROLOGY"},tiles=tiles)
        self.assertEqual(holy_site_options(self.rules,**opts),{at:5})
        for update in (dict(techs=set()),dict(specialty_used=1),dict(already_placed=True),dict(city_id="b")):
            self.assertEqual(holy_site_options(self.rules,**dict(opts,**update)),{})
        self.assertEqual(holy_site_options(self.rules,**dict(opts,population=4,specialty_used=1)),{at:5})
        self.assertFalse(holy_site_options(self.rules,**dict(opts,tiles=dict(tiles)|{at:facts(feature=F,city_id="a")})))
        self.assertFalse(holy_site_options(self.rules,**dict(opts,tiles=dict(tiles)|{center:facts(visible=False)})))

    def test_installed_catalog_if_available(self):
        path = Path.home() / "AppData/Local/Firaxis Games/Sid Meier's Civilization VI/Cache/DebugGameplay.sqlite"
        path = Path(os.environ.get("CIV6_RULES_DB",path))
        if not path.exists():
            self.skipTest("installed rules not available")
        rules=read_holy_site_rules(path)
        self.assertEqual((rules.base_cost,rules.population_step,rules.japan),(54,3,1))
        self.assertEqual(holy_site_adjacency(rules,[facts(M),facts(M),facts(district=D),facts(),facts(),facts()]),2)
        self.assertEqual(holy_site_adjacency(rules,[facts(M),facts(M),facts(district=D),facts(),facts(),facts()],
                                             japanese=True),3)
