"""Offline entry points must run with sockets disabled."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch
from headless_six_map_screen import OLD_MAPS, screen


class HeadlessNoGameTest(unittest.TestCase):
    def test_demo_cli_does_not_open_a_socket(self):
        script = Path(__file__).with_name("headless_opening.py")
        out = StringIO()
        with patch("socket.socket", side_effect=AssertionError("headless opened a socket")):
            with patch.object(sys, "argv", [str(script), "--demo", "--turns", "8"]):
                with redirect_stdout(out):
                    with self.assertRaises(SystemExit) as stopped:
                        runpy.run_path(str(script), run_name="__main__")
        self.assertEqual(stopped.exception.code, 0)
        report = json.loads(out.getvalue())
        self.assertIs(report["simulation_only"], True)

    def test_screen_rejects_same_save_hash_with_wrong_runtime_seeds(self):
        first = next(iter(OLD_MAPS))
        manifest = [{"slot": s, "sha": "0" * 64} for s in OLD_MAPS]
        observed = {"slot": first, "map_id": OLD_MAPS[first], "sha": "0" * 64,
                    "candidates": [{}, {}, {}]}
        with patch("pathlib.Path.read_text", return_value=json.dumps(manifest)), \
            patch("headless_six_map_screen.build", return_value={
                "jobs": [observed, {**observed, "map_id": "1930806447/216223414"}]
            }), patch("socket.socket", side_effect=AssertionError("screen opened a socket")):
            report = screen(Path("events"), Path("manifest"))
        self.assertEqual(report["maps_screened"], 1)
        self.assertEqual(report["policy_estimates"], 3)
        self.assertIs(report["native_outcomes"], False)


if __name__ == "__main__":
    unittest.main()
