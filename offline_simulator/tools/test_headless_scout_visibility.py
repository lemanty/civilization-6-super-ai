import unittest

from headless_campaign_world import CampaignWorld, Unit
from headless_fr2_scout_shadow import scout_frontier_policy


class ScoutVisibilityTest(unittest.TestCase):
    def world(self, hidden):
        tiles = {(x,0):dict(terrain="land", terrain_type="plain", resource=None,
                            safe=True, occupied=False, site_allowed=x==4, owner=-1)
                 for x in range(5)}
        tiles[4,0]["resource"] = hidden
        return CampaignWorld(tiles=tiles, visible=[(0,0),(1,0),(2,0)], layout="axial",
            settlers=[Unit("settler",(0,0),2,2)], scouts=[Unit("warrior",(1,0),2,2)],
            edges={((1,0),(2,0)):1,((2,0),(3,0)):1},
            sight={(0,0):[(0,0),(1,0)],(1,0):[(1,0),(2,0)],
                   (2,0):[(2,0),(3,0),(4,0)],(3,0):[(3,0),(4,0)],(4,0):[(4,0)]})

    def test_scout_reveals_land_to_settler_only_once_it_moves(self):
        a,b = self.world("RESOURCE_WHEAT"),self.world("RESOURCE_DEER")
        scores={"plain":1}
        leaked = ("RESOURCE_WHEAT","RESOURCE_DEER")
        obs1,graph1,sites1 = a.observations("warrior",scores,leaked,scout=True)
        self.assertEqual((obs1,graph1,sites1),b.observations("warrior",scores,leaked,scout=True))
        self.assertNotIn((4,0),sites1)
        self.assertFalse(dict(zip(obs1["action_ids"],obs1["legal_action_mask"]))["FOUND"])
        move = scout_frontier_policy()(obs1,graph1,sites1)
        event = a.act("warrior",move,scout=True)
        self.assertEqual(event["newly_visible"],[(3,0),(4,0)])
        self.assertIn((4,0),a.observations("settler",scores)[2])
        self.assertEqual(a.units["settler"].moves_remaining,2)
        self.assertEqual(a.scouts["warrior"].moves_remaining,1)
        a.next_turn()
        self.assertIn((4,0),a.visible)
        self.assertEqual(a.scouts["warrior"].moves_remaining,2)
