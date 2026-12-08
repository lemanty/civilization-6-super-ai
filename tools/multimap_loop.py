"""Local multi-map opening collection and grouped outcome regression."""
import hashlib
import json
import msvcrt
import time
from datetime import datetime
from pathlib import Path
import numpy as np
import xgboost as xgb
from paris_pair_test import ask,read_state
from opening_score import QUERY,FIELDS,score
from settlement import settle,advance
from expansion_settlers import track
from multimap_strategy import checkpoint
from prophet_race import prophet_race
from citizen_tiles import focus_tile
from episode_review import review
GUARD=Path(__file__).with_name("capital_guard.lua").read_text()

OUT=Path("runs/multimap-t60")
LOG=OUT/"events.jsonl"
MODELPATH=OUT/"site_value.json"
MAPS=json.loads((OUT/"maps.json").read_text(encoding="utf-8-sig"))
IDENT='''local cfg=PlayerConfigurations[0] return table.concat({Game.GetCurrentGameTurn(),Game.GetLocalPlayer(),Players[0]:GetCities():GetCount(),MapConfiguration.GetValue("RANDOM_SEED"),GameConfiguration.GetValue("GAME_SYNC_RANDOM_SEED"),cfg:GetCivilizationTypeName(),cfg:GetLeaderTypeName(),GameConfiguration.GetRuleSet(),GameInfo.GameSpeeds[GameConfiguration.GetGameSpeedType()].GameSpeedType},"|")'''


def events():
    return [json.loads(l) for l in LOG.read_text().splitlines() if l] if LOG.exists() else []


def write(**fields):
    with LOG.open("a",encoding="utf8") as f:
        f.write(json.dumps(dict(time=datetime.now().isoformat(timespec="seconds"),**fields))+"\n")


def features(site,japan):
    return [site[3],site[4],site[5],site[6],int(site[0]!=-1),int(japan)]


def current(e):
    return e.get("protocol")== (3 if e.get("group")=="JP" else 2)


def fit():
    rows=[e for e in events() if e["stage"]=="endpoint" and e["mode"] in ("in_place","explore","heuristic") and current(e)]
    held={m["sha"] for m in MAPS[-2:]}
    for group in ("FR","JP"):
        test=[e for e in rows if e["sha"] in held and e["group"]==group]
        test_seeds={e["map_id"] for e in test}
        train=[e for e in rows if e["group"]==group and e["sha"] not in held and e["map_id"] not in test_seeds]
        if len({e["map_id"] for e in train})<2 or not test or len({e["development"]["total"] for e in train})<2:
            continue
        signature=hashlib.sha256(json.dumps([(e["time"],e["sha"],e["mode"]) for e in train+test]).encode()).hexdigest()
        if (OUT/f"site_value_{group}.json").exists() and any(e.get("data_signature")==signature and e.get("group")==group for e in events()):
            continue
        def xy(items):
            return xgb.DMatrix(np.array([e["features"] for e in items]),label=[e["development"]["total"] for e in items])
        model=xgb.train(dict(objective="reg:squarederror",max_depth=2,eta=.12,nthread=2,seed=42),xy(train),num_boost_round=25)
        temp=OUT/f"site_value_{group}.tmp.json"
        model.save_model(temp)
        temp.replace(OUT/f"site_value_{group}.json")
        y=xy(test).get_label()
        write(stage="fit",group=group,data_signature=signature,train=len(train),held_out=len(test),held_out_maps=sorted(test_seeds),
              mae=float(np.mean(abs(model.predict(xy(test))-y))),constant_mae=float(np.mean(abs(np.mean(xy(train).get_label())-y))))


def load(m):
    old=ask("return tostring(Automation.IsAutoStartEnabled())")
    ask("RL60_PRELOAD=true return true")
    ask("Automation.SetAutoStartEnabled(true) return true")
    try:
        slot=m["slot"]
        ask(f'local f={{Name="{slot}",Location=SaveLocations.LOCAL_STORAGE,Type=SaveTypes.SINGLE_PLAYER,Directory=SaveDirectories.DEFAULT,IsAutosave=false,IsQuicksave=false}} return tostring(Network.LoadGame(f,ServerType.SERVER_TYPE_NONE))')
        time.sleep(12)
        deadline=time.monotonic()+180
        while time.monotonic()<deadline:
            try:
                data=read_state(IDENT).split("|")
                if ask("return tostring(RL60_PRELOAD)")=="nil" and data[:3]==["1","0","0"] and data[5]==("CIVILIZATION_JAPAN" if m["group"]=="JP" else "CIVILIZATION_FRANCE"):
                    return data
            except (ValueError,OSError,RuntimeError):
                pass
            time.sleep(1)
        raise TimeoutError("Unsettled starting position not confirmed")
    finally:
        ask("Automation.SetAutoStartEnabled("+old+") return true")


def run(m,mode,trial=None):
    since=time.monotonic()
    ctx=dict(expansion_policy=1,protocol=3 if m["group"]=="JP" else 2,slot=m["slot"],sha=m["sha"],mode=mode,group=m["group"])
    def log(stage,**kw):
        if trial is None:write(stage=stage,**(ctx | kw))
        else:trial.log(stage,**kw)
    log("loading")
    data=load(m)
    if data[-2:]!=["RULESET_EXPANSION_2","GAMESPEED_ONLINE"]:raise ValueError(data)
    ctx["map_id"]=data[3]+"/"+data[4]
    old_ids={e["map_id"] for e in events() if e.get("sha")==m["sha"] and "map_id" in e}
    if old_ids and old_ids!={ctx["map_id"]}:raise ValueError("Seed mismatch")
    jp=m["group"]=="JP"
    if jp and data[6]!="LEADER_HOJO":raise ValueError(data[6])
    log("identified",leader=data[6],settings=data[-2:])
    ask("UI.SetWorldRenderView(WorldRenderView.VIEW_2D) return true")
    predictor=None
    modelpath=OUT/f"site_value_{m['group']}.json"
    if mode=="learned":
        model=xgb.Booster();model.load_model(modelpath)
        predictor=lambda r:float(model.predict(xgb.DMatrix(np.array([features(r,jp)])))[0])
    x,y,site=settle(mode,log,predictor)
    if jp:
        from faith_opening import research
        research()
    if trial:trial.start(x,y,ctx["map_id"])
    else:focus_tile(log,"food_first")
    expansion_units={}
    last=-1
    while True:
        turn,player,cities,ms,gs,*_=read_state(IDENT).split("|")
        turn=int(turn)
        if ms+"/"+gs!=ctx["map_id"]:raise RuntimeError("Session changed")
        if turn>60:raise RuntimeError("Endpoint overshoot")
        if turn==60:
            raw=read_state(QUERY.replace("c:GetX()==65 and c:GetY()==37",f"c:GetX()=={x} and c:GetY()=={y}")).split("|")
            if raw[:3]!=["60",ms,"false"]:raise RuntimeError("Unstable endpoint")
            milestones=dict(zip(("settler_turn","second_city_turn"),trial.metrics())) if trial else {}
            log("endpoint",**milestones,religion=prophet_race() if jp else None,features=features(site,jp),seconds=round(time.monotonic()-since,2),
                cities=int(cities),development=score(dict(zip(FIELDS,map(float,raw[3:]),strict=True))))
            return
        if player!="0":raise RuntimeError("Missing local player at checkpoint")
        if turn==last:advance();continue
        last=turn
        if trial:trial.step(turn)
        active_settlers=track(turn,expansion_units,log)
        checkpoint(jp,log)
        if mode=="capital_guard":
            log("capital_guard",turn=turn,decision=ask(GUARD))
        chunk=min(2 if jp or active_settlers else 4,60-turn)
        if trial and turn<15:chunk=1
        ask(f"AutoplayManager.SetReturnAsPlayer(0) AutoplayManager.SetObserveAsPlayer(PlayerTypes.OBSERVER) AutoplayManager.SetTurns({chunk}) AutoplayManager.SetActive(true) return true")
        deadline=time.monotonic()+150
        while time.monotonic()<deadline:
            time.sleep(2)
            try:
                t,active,who=read_state('return table.concat({Game.GetCurrentGameTurn(),tostring(AutoplayManager.IsActive()),Game.GetLocalPlayer()},"|")').split("|")
                if int(t)>turn and active=="false" and who=="0":break
            except (RuntimeError,OSError):continue
        else:raise TimeoutError("Autoplay did not return control")
        log("checkpoint",turn=int(t))


def main(plan_path=None, pairs_only=False, collect=False):
    with (OUT/"queue.lock").open("a+b") as lock:
        while True:
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
                break
            except OSError:
                time.sleep(15)
        if collect:
            for m in MAPS:
                data=load(m)
                if data[-2:]!=["RULESET_EXPANSION_2","GAMESPEED_ONLINE"]:
                    raise ValueError(data)
                context=dict(slot=m["slot"],sha=m["sha"],mode="in_place",map_id="/".join(data[3:5]))
                def record(stage,**kw):write(stage=stage,**(context | kw))
                record("loading")
                settle("in_place",record)
                from citizen_tiles import inspect
                record("citizen_snapshot",**inspect())
            return
        if plan_path:
            from settler_trial import run_pairs
            run_pairs(plan_path,MAPS,run)
            if pairs_only:return
        modes=("capital_guard","heuristic","in_place","explore","learned")
        while True:
            done={(e["sha"],e["mode"]) for e in events() if e["stage"]=="endpoint" and current(e)}
            candidates={e["sha"] for e in events() if e["stage"]=="endpoint" and current(e)
                        and e["mode"]=="heuristic" and e["sha"] not in {m["sha"] for m in MAPS[-2:]}
                        and not e["development"]["raw"]["capital_held"]}
            if all((m["sha"],mode) in done for m in MAPS for mode in modes if mode!="capital_guard" or m["sha"] in candidates):
                write(stage="cycle_finished",protocol=2,completed=len(done))
                return
            for mode in modes:
                for m in MAPS[1:]+MAPS[:1]:
                    if mode=="capital_guard" and m["sha"] not in candidates:continue
                    if (m["sha"],mode) in done:continue
                    if mode=="learned" and not (OUT/f"site_value_{m['group']}.json").exists():continue
                    while True:
                        try:
                            read_state("return Game.GetCurrentGameTurn()")
                            break
                        except (RuntimeError,OSError,KeyError):
                            time.sleep(30)
                    try:
                        run(m,mode)
                        fit()
                    except Exception as exc:
                        write(stage="failed",protocol=2,slot=m["slot"],mode=mode,error=repr(exc))
                        time.sleep(15)
                    review()
            time.sleep(30)
if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--screen-plan",type=Path)
    parser.add_argument("--pairs-only",action="store_true")
    parser.add_argument("--collect-openings",action="store_true")
    args=parser.parse_args()
    if args.pairs_only and not args.screen_plan:parser.error("--pairs-only requires --screen-plan")
    if args.collect_openings and args.screen_plan:parser.error("choose collection or replay")
    main(args.screen_plan,args.pairs_only,args.collect_openings)
