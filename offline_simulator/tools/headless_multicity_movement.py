"""Run the frozen FR3 movement policy as an offline city-founding adapter."""
import hashlib
import json
from pathlib import Path

from headless_fr3_settler_q import fixture, options, state
from headless_unit_env import UnitEnv

DEFAULT = Path(__file__).resolve().parents[1] / "runs/headless-fr3-settler-q-20261209-01.json"


def journey(weights_path=None):
    model = json.loads(Path(weights_path or DEFAULT).read_text(encoding="utf-8-sig"))
    rows = model["weights"]
    fingerprint = hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()
    if model["policy_sha256"] != fingerprint or model["scope"] != "captured_fr3_movement_only":
        raise ValueError("unexpected FR3 movement policy artifact")
    values = {(tuple(key), action): value for key, action, value in rows}
    if len(values) != len(rows):
        raise ValueError("duplicate values in movement model")
    env = UnitEnv.from_row(fixture())
    obs = env.reset()
    start_turn = obs["turn"]
    decisions = []
    while not env.completed and len(decisions) < 16:
        allowed = [action for action in options(obs) if (state(obs), action) in values]
        if not allowed:
            raise ValueError("no learned action at this legal FR3 boundary")
        action = max(allowed, key=lambda a: values[state(obs), a])
        obs, _, terminated, _, info = env.step(action)
        if not info["accepted"]:
            raise AssertionError("frozen movement selected a masked action")
        decisions.append(dict(action_id=action, event=info["event"]))
        if terminated:
            return dict(start_turn=start_turn, end_turn=obs["turn"], decisions=decisions,
                        founding_event=info["event"], policy_sha256=fingerprint,
                        map_id=fixture()["map_id"], scope="captured FR3 corridor only")
    raise ValueError("FR3 model did not found a city within the captured corridor")
