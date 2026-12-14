import unittest

from headless_campaign_world import CampaignWorld, Unit
from headless_offline_settler_policy import choose_site_action


class FogMemoryTest(unittest.TestCase):
    def world(self, alternate=False):
        pts=[(x,0) for x in range(5)]
        a,b,c,d,e=pts
        tiles={p:dict(terrain="land",terrain_type="hills" if p==c and alternate else "grass",
                      resource="copper" if p==c and alternate else None,
                      owner=-1,safe=True,occupied=False,site_allowed=p in (a,d,e)) for p in pts}
        edges={(a,b):1,(b,a):1,(b,c):1+(1 if alternate else 0),(c,d):1,(d,e):1}
        sight={a:(a,b),b:(a,b,c),c:(b,c,d),d:(c,d,e),e:(d,e)}
        return CampaignWorld(tiles=tiles,edges=edges,sight=sight,layout="axial",
                             settlers=[Unit("s",a,2,2)],scouts=[Unit("w",a,2,2)],
                             visible=(a,b))

    def test_both_policies_receive_same_data_until_scout_reveals_hidden_plot(self):
        w1,w2=self.world(),self.world(True)
        def observation(w,unit,scout):
            return w.observations(unit,{"grass":1,"hills":3},("copper",),{"copper":20},scout=scout)
        for unit,scout in (("s",False),("w",True)):
            lhs,rhs=observation(w1,unit,scout),observation(w2,unit,scout)
            self.assertEqual(lhs,rhs)
            self.assertEqual(choose_site_action(*lhs),choose_site_action(*rhs))
        for w in (w1,w2):
            move=w.act("w","MOVE_D0",scout=True)
            self.assertEqual(move["newly_revealed"],[(2,0)])
        self.assertNotEqual(observation(w1,"s",False),observation(w2,"s",False))

    def test_returning_fog_exposes_last_seen_terrain_only(self):
        w=self.world(True)
        w.act("w","MOVE_D0",scout=True)
        w.act("w","MOVE_D3",scout=True)
        w.next_turn()
        w._tiles[(2,0)].update(resource="iron",occupied=True,terrain_type="forest")
        fog,edges,scores=w.observations("s",{"grass":1})
        self.assertEqual(fog["explored_fog_terrain"],[
            {"xy":(2,0),"terrain":"land","terrain_type":"hills"}])
        self.assertFalse(any((2,0) in edge for edge in edges))
        self.assertNotIn((2,0),scores)
        w.act("w","MOVE_D0",scout=True)
        reopened,_,_=w.observations("s",{"grass":1})
        self.assertEqual(reopened["explored_fog_terrain"],[])
        self.assertTrue(next(t for t in reopened["visible_tiles"] if tuple(t["xy"])==(2,0))["occupied"])

    def test_one_way_scout_edge_does_not_invent_return_path(self):
        w=self.world()
        # At this position only the forward edge was surveyed. The reverse
        # quote must not be filled in by treating the map as undirected.
        del w._edges[((1,0),(0,0))]
        del w._outgoing[(1,0)][(0,0)]
        w.act("w","MOVE_D0",scout=True)
        obs,edges,_=w.observations("w",{"grass":1},scout=True)
        self.assertNotIn(((1,0),(0,0)),edges)
        self.assertFalse(dict(zip(obs["action_ids"],obs["legal_action_mask"]))["MOVE_D3"])
        before=(w.turn,w.visible,w.scouts["w"])
        with self.assertRaisesRegex(ValueError,"masked action"):
            w.act("w","MOVE_D3",scout=True)
        self.assertEqual((w.turn,w.visible,w.scouts["w"]),before)

    def test_route_helper_cannot_probe_an_edge_from_an_explored_but_fogged_plot(self):
        w=self.world()
        hidden,near=(2,0),(1,0)
        # The scenario has a surveyed directed edge from the hill to the
        # neighbor. A route query reveals its cost only while the hill is in sight.
        w._edges[hidden,near]=2
        w._outgoing.setdefault(hidden,{})[near]=2
        self.assertEqual(w.outgoing_edges(hidden),{})
        w.act("w","MOVE_D0",scout=True)
        self.assertEqual(w.outgoing_edges(hidden),{near:2})
        w.act("w","MOVE_D3",scout=True)
        w.next_turn()
        self.assertIn(near,w.visible)
        self.assertNotIn(hidden,w.visible)
        self.assertEqual(w.outgoing_edges(hidden),{})
        w.act("w","MOVE_D0",scout=True)
        self.assertEqual(w.outgoing_edges(hidden),{near:2})
