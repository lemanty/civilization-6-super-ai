"""Lightweight offline Q-learning for the captured FR3 settler branch.

This is a subsystem training run, not a model or T60 acceptance checkpoint.
Train on legal observations only. No game AI or server is used.
"""
import argparse
import hashlib
import json
from pathlib import Path
from random import Random

from headless_unit_env import UnitEnv, ACTION_IDS, world

PARENT="4796172C2E18DC6D830D992F4B82AC62AB7A31BFBB3DC7264CC74317BBEC13D7"


def fixture():
    capital=(68,34)
    route=((68,35),(68,36),(67,37),(67,38))
    base=world.demo()
    base.update(source="captured",map_id="1959513142/1959513141",parent_sha256=PARENT,
                capture_id="native-fr3-second-city-01",coordinate_layout="odd-r",
                start_turn=15,last_turn=17,target=route[-1])
    base["tiles"]=[dict(xy=xy,terrain="land",visible=True,safe=True,occupied=False,
                        owner=0 if xy==capital else -1,founding_observed_legal=xy==route[-1],
                        evidence="native-fr3-diagnostic:"+str(xy))
                   for xy in (capital,*route)]
    base["edges"]=[dict({"from":a,"to":b},cost=c,legal=True,evidence=source)
                   for a,b,c,source in zip(route,route[1:],(2,1,1),
                       ("native-fr3-t15-settler-hill-01","native-fr3-t16-settler-tundra-01",
                        "native-fr3-t16-settler-site-01"),strict=False)]
    base["cities"]=[dict(id="65536",xy=capital,owner=0,founded_by=0,evidence="native-fr3-capital")]
    base["settler"].update(id="327683",xy=route[0],evidence="native-fr3-t15-checkpoint-01")
    return base


def state(o):
    u=o["settler"]
    return (o["turn"],*u["xy"],u["moves_remaining"]) if u else None


def options(o):
    return [a for a,legal in zip(ACTION_IDS,o["legal_action_mask"],strict=True) if legal]


def episode(env,values,rng,learn):
    o=env.reset()
    path=[]
    for _ in range(16):
        available=options(o)
        if not available:
            break
        s=state(o)
        vals=[values.get((s,a),0) for a in available]
        if learn and rng.random()<.24:
            action=rng.choice(available)
        else:
            action=rng.choice([a for a,v in zip(available,vals,strict=True) if v==max(vals)])
        nxt,reward,terminated,truncated,info=env.step(action)
        if not info["accepted"]:
            raise AssertionError("policy selected a masked action")
        path.append(action)
        if learn:
            k=s,action
            present=values.get(k,0)
            future=max((values.get((state(nxt),a),0) for a in options(nxt)),default=0)
            values[k]=present+.3*(reward-.01+.96*future-present)
        o=nxt
        if terminated or truncated:
            break
    return dict(found=o["terminated"],turn=o["turn"],path=path,cities=o["own_city_count"])


def train(n=512):
    if type(n) is not int or not 1<=n<=50000:
        raise ValueError("invalid number of episodes")
    env=UnitEnv.from_row(fixture())
    data={}
    rng=Random(20261209)
    for _ in range(n):
        episode(env,data,rng,True)
    scored={key:[episode(env,policy,Random(seed),False) for seed in range(1000,1128)]
            for key,policy in (("untrained",{}),("trained",data))}
    table=[[list(k),a,round(v,8)] for (k,a),v in sorted(data.items())]
    return dict(scope="captured_fr3_movement_only",training_episodes=n,eval_trials_each=128,
                eval_reuses_training_scenario=True,native_t60_mean=None,offline_t60_mean=None,
                stop_target_reached=False, action_count=len(table),
                founded={k:sum(d["found"] for d in ds) for k,ds in scored.items()},
                sample_trained_trace=scored["trained"][0],weights=table,
                policy_sha256=hashlib.sha256(json.dumps(table,separators=(",",":")).encode()).hexdigest())


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episodes",type=int,default=512)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    report=json.dumps(train(args.episodes),indent=2)+"\n"
    if args.output:
        with args.output.open("x",encoding="utf-8") as out:
            out.write(report)
    print(report,end="")
