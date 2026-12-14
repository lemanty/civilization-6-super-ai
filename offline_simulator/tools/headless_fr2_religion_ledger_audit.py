"""Scoped FR2 completion-boundary audit, not an autonomous route replay."""
from decimal import Decimal

from headless_campaign_economy import SHRINE
from headless_fr2_expansion_witness import PARENT

EVENTS = {"site": 21, "shrine": 25}


def audit(archive, model_timeline):
    if archive.get("save_sha256") != PARENT:
        raise ValueError("wrong FR2 archive provenance")
    native = {}
    for row in archive["logs"]["religion"]["rows"]:
        value = row["data"]
        if isinstance(value, dict):
            turn = value["turn"]
            if turn in native:
                raise ValueError("duplicate native FR2 boundary")
            native[turn] = value

    # The offline clone independently builds both structures. It need not
    # complete them on the same calendar turn. Match completion and next tick.
    endings = {k: [] for k in EVENTS}
    model = [r["economic"] for r in model_timeline]
    for index, frame in enumerate(model):
        event, = frame["city_events"].values()
        if "district_completed" in event:
            if event["district_completed"]["id"] != "DISTRICT_HOLY_SITE":
                raise ValueError("unexpected model completion")
            endings["site"].append(index)
        if event.get("building_completed", {}).get("id") == SHRINE:
            endings["shrine"].append(index)
    if any(len(indices) != 1 for indices in endings.values()) or endings["site"][0] >= endings["shrine"][0]:
        raise ValueError("missing or unordered isolated model completions")

    amounts = lambda x: Decimal(str(x))
    rows = []
    for label, turn in EVENTS.items():
        field = "site_done" if label == "site" else "shrine_done"
        if (native[turn-1][field] is not False or native[turn][field] is not True
                or native[turn+1][field] is not True
                or len({native[k]["site"] for k in (turn-1,turn,turn+1)})!=1):
            raise ValueError("not the same native completion boundary")
        for offset in (0,1):
            i=endings[label][0]+offset
            pred=model[i]
            old, new=native[turn+offset-1], native[turn+offset]
            # Rebase gold on witnessed gross and the starting balances. Only
            # modeled upkeep, faith, and Prophet point timing are under test.
            expected={"gold":amounts(old["gold"])+amounts(old["gold_yield"])
                         -pred["holy_site_gold_maintenance"]-pred["shrine_gold_maintenance"],
                      "faith":amounts(old["faith"])+amounts(pred["faith_ledger"]["faith_income_milli"])/1000,
                      "prophet":amounts(old["prophet"])+amounts(pred["base_religious_prophet_points"]["income_milli"])/1000}
            actual={k:amounts(new[k]) for k in expected}
            rows.append({"completion":label,"native_turn":turn+offset,"sim_turn":model_timeline[i]["turn"],
                         "simulated_closing":expected,"native_closing":actual,
                         "delta":{k:expected[k]-actual[k] for k in expected}})
    return dict(scope="FR2 religious maintenance and base credits at completion boundaries",
                resolved=all(not any(r["delta"].values()) for r in rows), original_gross_gold_is_input=True,
                independent_actions_or_whole_campaign=False, rows=rows)
