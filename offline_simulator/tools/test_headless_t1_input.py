import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from headless_t1_input import digest, load_native_t1
from headless_six_map_screen import OLD_MAPS
from native_t1_map_export import parse


class TestNativeT1Input(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.slot = "RL60_FR2_3B8617A6"
        cls.parent = "3b8617a67cdbb2fce1de2ed9e958767f01f752fec71c909d3d3410a9518e5f7f"
        cls.rules = b'{"provenance":{"profile":"test"}}'
        rows = ["H|74|46|3404|CIVILIZATION_FRANCE"]
        for i in range(3404):
            fog = "true|true" if i == 0 else "false|false"
            rows.append(f"T|{i}|{i%74}|{i//74}|TERRAIN_GRASS|-|-|-1|{fog}|false|false|false|2|0|0|0|0|0")
        rows.append("U|65537|0|0|UNIT_SETTLER|2")
        raw = ";".join(rows)
        cls.data = parse(raw)
        cls.data.update(schema="civ6-native-t1-map-v1", identity=dict(
            slot=cls.slot, turn=1, player=0, map_id=OLD_MAPS[cls.slot], leader="LEADER_ELEANOR_FRANCE",
            ruleset="RULESET_EXPANSION_2", game_speed="GAMESPEED_ONLINE"), provenance=dict(
            parent_sha256=cls.parent, rules_catalog_sha256=digest(cls.rules),
            rules_catalog={"profile":"test"}, capture_sha256=digest(raw.encode())))

    def run_import(self, data, *, rules=None):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root/"capture.json").write_text(json.dumps(data), encoding="utf-8")
            (root/"pinned.json").write_text(json.dumps([{"slot": self.slot, "sha": self.parent.upper()}]),
                                            encoding="utf-8")
            (root/"rules.json").write_bytes(self.rules if rules is None else rules)
            return load_native_t1(root/"capture.json", slot=self.slot, pinned_maps_path=root/"pinned.json",
                                  rules_catalog_path=root/"rules.json")

    def test_roundtrip_native_shape(self):
        self.assertEqual(self.run_import(self.data), self.data)

    def test_reject_wrong_parent_rules_or_seed(self):
        data = copy.deepcopy(self.data)
        data["provenance"]["parent_sha256"] = "a"*64
        with self.assertRaisesRegex(ValueError, "parent SHA"):
            self.run_import(data)
        with self.assertRaisesRegex(ValueError, "rules catalog"):
            self.run_import(self.data, rules=self.rules+b" ")
        data = copy.deepcopy(self.data)
        data["identity"]["map_id"] = OLD_MAPS["RL60_FR3_4796172C"]
        with self.assertRaisesRegex(ValueError, "identity"):
            self.run_import(data)

    def test_reject_missing_fields_and_edited_payload(self):
        data = copy.deepcopy(self.data)
        del data["map"]["tiles"][1]["yields"]["faith"]
        with self.assertRaisesRegex(ValueError, "plot yields"):
            self.run_import(data)
        data = copy.deepcopy(self.data)
        data["map"]["tiles"][1]["yields"]["production"] = 1
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.run_import(data)

    def test_reject_false_valid_looking_fog_and_already_settled(self):
        data = copy.deepcopy(self.data)
        data["map"]["tiles"][1]["visible"] = True
        with self.assertRaisesRegex(ValueError, "plot flags"):
            self.run_import(data)
        data = copy.deepcopy(self.data)
        data["cities"] = [{"id": 65536, "xy": [0,0], "population":1, "capital": True}]
        with self.assertRaisesRegex(ValueError, "only unsettled"):
            self.run_import(data)


if __name__ == "__main__":
    unittest.main()
