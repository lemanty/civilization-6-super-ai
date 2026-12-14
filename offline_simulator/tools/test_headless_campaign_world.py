"""World state, fog non-interference, and external-policy regression."""
import unittest

from headless_campaign_world import CampaignWorld, Unit
from headless_offline_settler_policy import choose_site_action

A,B,C,D,E,H = [(i,0) for i in range(6)]


def world(*, hidden_kind="grass", hidden_resource="iron", hidden_edge=False, scouts=(), scout_move_filter=None):
    tiles = {
        xy: dict(terrain="land",terrain_type=hidden_kind if xy==H else "grass",
                 resource=hidden_resource if xy==H else None,safe=True,occupied=False,
                 owner=-1,site_allowed=xy in (A,E,H))
        for xy in (A,B,C,D,E,H)
    }
    edges={(a,b):1 for a,b in zip((A,B,C,D),(B,C,D,E),strict=True)}
    if hidden_edge:
        edges[E,H]=1
    return CampaignWorld(tiles=tiles,edges=edges,sight={A:[A,B,C],B:[A,B,C],C:[B,C,D],
                          D:[C,D,E],E:[D,E,H],H:[E,H]},settlers=[Unit("founder",A,2,2)],
                         visible=[A,B],layout="axial",minimum_city_distance=4,scouts=scouts,
                         scout_move_filter=scout_move_filter)


class WorldTest(unittest.TestCase):
    def test_found_spawn_route_found_without_duplicate_entity_or_extra_turn(self):
        state=world()
        policy=lambda unit: choose_site_action(*state.observations(unit,{"grass":1}))
        self.assertEqual(policy("founder"),"FOUND")
        first=state.act("founder","FOUND")
        self.assertEqual(first["owned_cities"],1)
        self.assertEqual(first["xy"],A)
        self.assertNotIn("founder",state.units)
        with self.assertRaisesRegex(ValueError,"placement"):
            state.spawn("founder",A,2)
        with self.assertRaisesRegex(ValueError,"city center"):
            state.spawn("outside",B,2)

        self.assertEqual(state.next_turn(),2)
        state.spawn("born",A,2)
        with self.assertRaisesRegex(ValueError,"masked"):
            state.act("born","FOUND")
        self.assertEqual(state.act("born","MOVE_D0")["xy"],B)
        state.act("born","WAIT")
        self.assertEqual(state.turn,2)
        self.assertEqual(state.units["born"].moves_remaining,0)
        with self.assertRaisesRegex(ValueError,"masked"):
            state.act("born","MOVE_D0")
        self.assertEqual(state.next_turn(),3)
        state.spawn("second",A,1)
        with self.assertRaisesRegex(ValueError,"masked"):
            state.act("second","MOVE_D0")
        self.assertEqual(state.act("born","MOVE_D0")["xy"],C)
        self.assertEqual(state.act("born","MOVE_D0")["xy"],D)
        self.assertEqual(state.units["second"].moves_remaining,1)
        self.assertEqual(state.next_turn(),4)
        self.assertEqual(policy("born"),"MOVE_D0")
        self.assertEqual(state.act("born","MOVE_D0")["xy"],E)
        self.assertEqual(policy("born"),"FOUND")
        event=state.act("born","FOUND")
        self.assertEqual(event["owned_cities"],2)
        self.assertTrue(event["settler_consumed"])
        self.assertEqual(state.cities,{first["city_id"]:A,event["city_id"]:E})
        self.assertEqual(set(state.units),{"second"})

    def test_fog_hides_unseen_changes_and_extra_initial_sight(self):
        first=world()
        second=world(hidden_kind="hills",hidden_resource="uranium",hidden_edge=True)
        values={"grass":1,"hills":2}
        self.assertEqual(first.visible,{A,B})
        self.assertEqual(first.observations("founder",values),
                         second.observations("founder",values))
        self.assertEqual(first.act("founder","MOVE_D0")["xy"],B)
        self.assertEqual(second.act("founder","MOVE_D0")["xy"],B)
        self.assertEqual(first.observations("founder",values),
                         second.observations("founder",values))
        self.assertIn(C,first.visible)
        self.assertNotIn(H,first.visible)

    def test_known_routes_and_immediate_mask_agree_when_civilian_blocks(self):
        state = world()
        first = state.act("founder", "FOUND")
        state.next_turn()
        state.spawn("traveler", A, 2)
        state.act("traveler", "MOVE_D0")
        state.spawn_builder("builder", first["city_id"], 2, 3, remaining=2)
        self.assertEqual(state.builder_steps("builder"), {})
        self.assertEqual(state.outgoing_edges(A), {})
        state.next_turn()
        state.act("traveler", "MOVE_D0")
        self.assertEqual(state.builder_steps("builder"), {B: 1})
        state.move_builder("builder", B)
        state.spawn("follower", A, 2)
        obs, edges, _ = state.observations("follower", {"grass": 1})
        self.assertEqual(state.outgoing_edges(A), {})
        self.assertNotIn((A, B), edges)
        moves = dict(zip(obs["action_ids"], obs["legal_action_mask"], strict=True))
        self.assertFalse(moves["MOVE_D0"])
        with self.assertRaisesRegex(ValueError, "masked"):
            state.act("follower", "MOVE_D0")

    def test_scoped_scout_veto_does_not_deny_a_settler_or_later_turn(self):
        state=world(scouts=[Unit("scout",A,2,2)],
                    scout_move_filter=lambda world,u,target:
                    (world.turn,u.xy,u.moves_remaining,target)!=(1,B,1,C))
        self.assertEqual(state.act("scout","MOVE_D0",scout=True)["xy"],B)
        scoped=state.observation_args("scout",{"grass":1},scout=True)
        self.assertFalse(scoped["mask"]["MOVE_D0"])
        self.assertNotIn((B,C),scoped["known_edges"])
        self.assertEqual(state.observation_args("founder",{"grass":1})["known_edges"][B,C],1)
        with self.assertRaisesRegex(ValueError,"masked"):
            state.act("scout","MOVE_D0",scout=True)
        self.assertEqual(state.scouts["scout"].moves_remaining,1)
        self.assertEqual(state.next_turn(),2)
        self.assertEqual(state.act("scout","MOVE_D0",scout=True)["xy"],C)

    def test_scout_route_and_action_distinguish_civilian_and_scout_occupancy(self):
        state = world(scouts=[Unit("lead", B, 2, 2), Unit("trail", A, 2, 2)])
        scores = {"grass": 1}
        self.assertNotIn((A, B), state.observation_args("trail", scores, scout=True)["known_edges"])
        with self.assertRaisesRegex(ValueError, "masked"):
            state.act("trail", "MOVE_D0", scout=True)
        self.assertEqual(state.act("founder", "MOVE_D0")["xy"], B)
        self.assertEqual(state.act("lead", "MOVE_D0", scout=True)["xy"], C)
        view = state.observation_args("trail", scores, scout=True)
        self.assertEqual(view["known_edges"][A, B], 1)
        self.assertTrue(view["mask"]["MOVE_D0"])
        self.assertEqual(state.act("trail", "MOVE_D0", scout=True)["xy"], B)
        self.assertEqual(state.units["founder"].xy, B)

    def test_non_neighbor_edges_are_rejected(self):
        tile=dict(terrain="land",resource=None,safe=True,occupied=False,owner=-1,site_allowed=True)
        with self.assertRaisesRegex(ValueError,"non-neighbor"):
            CampaignWorld(tiles={A:tile,C:tile},edges={(A,C):1},sight={A:[A],C:[C]},
                          settlers=[Unit("first",A,2,2)],visible=[A],layout="axial")

    def test_rejected_scout_move_does_not_reveal_destination_or_spend_moves(self):
        state = world(scouts=[Unit("lead", B, 2, 2), Unit("trail", A, 2, 2)])
        old_visible = set(state.visible)
        old_observation = state.observations("trail", {"grass": 1}, scout=True)
        self.assertNotIn(C, old_visible)
        with self.assertRaisesRegex(ValueError, "masked"):
            state.act("trail", "MOVE_D0", scout=True)
        self.assertEqual(state.visible, old_visible)
        self.assertEqual(state.observations("trail", {"grass": 1}, scout=True), old_observation)
        self.assertEqual(state.turn, 1)
        self.assertEqual(state.act("founder", "MOVE_D0")["xy"], B)
        self.assertIn(C, state.visible)
        self.assertEqual(state.act("lead", "MOVE_D0", scout=True)["xy"], C)


if __name__ == "__main__":
    unittest.main()
