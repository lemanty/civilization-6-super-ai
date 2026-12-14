import unittest

from headless_land_units import native_edge_arrival_observed, native_one_edge_is_current_turn


class NativePathTimingTest(unittest.TestCase):
    def test_path_did_not_persist_after_native_turn_boundary(self):
        origin = (13, 262146, 2658)
        self.assertFalse(native_edge_arrival_observed(
            start=origin, readback=(14, 262146, 2658), target_plot=2732))
        self.assertTrue(native_edge_arrival_observed(
            start=origin, readback=(14, 262146, 2732), target_plot=2732))

    def test_old_or_unrelated_unit_snapshots_do_not_prove_arrival(self):
        for readback in ((12, 262146, 2732), (14, 327683, 2732)):
            with self.assertRaises(ValueError):
                native_edge_arrival_observed(
                    start=(13, 262146, 2658), readback=readback, target_plot=2732)

    def test_next_turn_request_is_not_immediate(self):
        self.assertFalse(native_one_edge_is_current_turn(
            {"plots":[2658,2732],"turns":[1,2]},source_plot=2658,target_plot=2732))
        self.assertTrue(native_one_edge_is_current_turn(
            {"plots":[2658,2732],"turns":[1,1]},source_plot=2658,target_plot=2732))

    def test_missing_turns_and_reverse_direction_rejected(self):
        for path in ({"plots":[2658,2732]}, {"plots":[2732,2658],"turns":[1,1]}):
            with self.assertRaises(ValueError):
                native_one_edge_is_current_turn(path,source_plot=2658,target_plot=2732)
