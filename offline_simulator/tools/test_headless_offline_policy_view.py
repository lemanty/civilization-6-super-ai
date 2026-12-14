import copy
import unittest
from headless_unit_env import ACTION_IDS
from headless_offline_policy_view import policy_inputs, choose_from_visible

class TestPolicyView(unittest.TestCase):
    def test_world_pair_and_reveal(self):
        here,seen,distant,remembered=(0,0),(1,0),(2,0),(3,0)
        tile=dict(terrain="land",resource=None,safe=True,occupied=False,owner=-1,
                  site_allowed=True,public_yield_score=3)
        truth={xy:dict(tile) for xy in (here,seen,distant,remembered)}
        other=copy.deepcopy(truth)
        other[distant].update(terrain="water",site_allowed=False,public_yield_score=90)
        other[remembered]["occupied"]=True
        other[seen]["resource"]="RESOURCE_IRON"
        state=dict(coordinate_layout="axial",turn=1,last_turn=60,seed="A",debug="A",
                   settler=dict(xy=here,owner=0,max_moves=2,moves_remaining=2))
        kwargs=dict(state=state,tile_truth=truth,visible={here,seen},disclosed_resources=set(),
                    known_edges={(here,seen):1,(seen,distant):1},terrain_scores={"land":3},
                    resource_scores={"RESOURCE_IRON":2},
                    mask={a:a in ("MOVE_D0","WAIT","FOUND") for a in ACTION_IDS})
        diff=dict(kwargs,state=dict(state,seed="B",debug="B"),tile_truth=other,
                  known_edges={(here,seen):1,(seen,distant):2})
        self.assertEqual(policy_inputs(**kwargs),policy_inputs(**diff))
        self.assertEqual(choose_from_visible(**kwargs),choose_from_visible(**diff))
        for change in (dict(visible={here,seen,distant}),dict(visible={here,seen,remembered}),
                       dict(disclosed_resources={"RESOURCE_IRON"})):
            self.assertNotEqual(policy_inputs(**(kwargs|change)),policy_inputs(**(diff|change)))
