"""Read-only AP comparison between independent FR2 traces, not path inputs."""
from headless_t1_input import require
from headless_unit_env import adjacent

PARENT = "3b8617a67cdbb2fce1de2ed9e958767f01f752fec71c909d3d3410a9518e5f7f"
MOVE_LOG = "7b0bea1559d20064572d3d5c1d4ceb2df7ee2a4dffd59c20f6a3beb214ac422a"


def observed_opening_exit(fixture):
    require(fixture["save_sha256"] == PARENT and fixture["logs"]["moves"]["sha256"] == MOVE_LOG,
            "wrong original FR2 movement archive")
    start, first, second = fixture["logs"]["moves"]["rows"][:3]
    require([r["stage"] for r in (start,first,second)] ==
            ["turn_start","settler_move","settler_move"], "not a contiguous native witness")
    snapshots = [r["data"] for r in (start,first,second)]
    s0=snapshots[0]
    require(len(s0["cities"])==1 and all(s["turn"]==13 and s["cities"]==s0["cities"]
            and s["gold"]==s0["gold"] for s in snapshots), "original economic/turn context changed")
    units, fixed = [], []
    for s in snapshots:
        u, = [u for u in s["units"] if u[1]=="UNIT_SETTLER"]
        units.append(u)
        fixed.append([v for v in s["units"] if v[1]!="UNIT_SETTLER"])
    require(fixed[0]==fixed[1]==fixed[2] and len({u[0] for u in units})==1
            and units[0][2:4]==s0["cities"][0][1:3]
            and units[0][4]==2 and all(0<=u[4]<=2 for u in units),
            "other units or starting movement changed")
    result = {}
    for u,v in zip(units,units[1:]):
        src,dst=tuple(u[2:4]),tuple(v[2:4])
        require(v[4] < u[4] and any(adjacent(src,"odd-r",k)==dst for k in range(6)),
                "native snapshot is not an adjacent applied move")
        result[src,dst]=(u[4],v[4])
    return result


def compare_settler_steps(fixture, rollout):
    native=observed_opening_exit(fixture)
    births=[q for frame in rollout["timeline"] if frame["economic"]
            for q in frame["economic"]["birth_requests"]]
    require(len(births)==1, "expected one independently produced settler")
    unit_id=f"produced-{births[0]['turn']}-0"
    result=[]
    for frame in rollout["timeline"]:
        for a in frame["actions"]:
            if a["unit_id"]!=unit_id or a["action"]!="move":
                continue
            src,dst=tuple(a["source"]),tuple(a["xy"])
            before,after=a["moves_before"],a["moves_after"]
            require(type(before) is int and type(after) is int and 0<=after<before
                    and before-after==a["cost"] and a["turn"]==frame["from_turn"],
                    "inconsistent simulator move receipt")
            original=native.get((src,dst))
            relation=("no_matching_witness" if original is None else
                      "entry_ap_differs" if original[0]!=before else
                      "ap_delta_agrees" if original[1]==after else "ap_delta_differs")
            result.append(dict(source=src,target=dst,offline_turn=a["turn"],offline_ap=[before,after],
                      native_turn=None if original is None else 13,native_ap=original,result=relation))
    return dict(steps=result,scope="same parent map, directed steps and entry AP only; different turns/forks",
                unverified=["route and bridge state","tile occupancy outside captured actors",
                            "arrival visibility and line of sight","other route edges"],native_parity=False)
