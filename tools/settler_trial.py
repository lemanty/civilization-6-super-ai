"""Apply a frozen screen result and record native game events for a paired trial."""
import hashlib
import json
import time
from datetime import datetime
from pathlib import Path
from citizen_tiles import focus_tile, inspect, toggle
from paris_pair_test import ask
from settler_screen import rank

HOOK = """
local stats={settler=0,city=0}
RL60SettlerStats=stats
Events.CityProductionCompleted.Add(function(p,id,kind,obj,cancelled)
 if p==0 and kind==0 and not (cancelled==true or cancelled==1) and stats.settler==0 then
  local row=GameInfo.Units[obj]
  if row and row.UnitType=="UNIT_SETTLER" then stats.settler=Game.GetCurrentGameTurn() end
 end
end)
Events.CityInitialized.Add(function(p,id)
 if p~=0 or stats.city~=0 then return end
 local c=Players[0]:GetCities():FindID(id)
 if c and c:GetOriginalOwner()==0 and (c:GetX()~=CAPX or c:GetY()~=CAPY) then
  stats.city=Game.GetCurrentGameTurn()
 end
end)
return true
"""
READ="return table.concat({RL60SettlerStats.settler,RL60SettlerStats.city},'|')"


class Trial:
    def __init__(self, plan, job, arm, out):
        self.job=job
        self.choice=job[arm]
        self.arm=arm
        self.plan=plan
        self.out=out
        self.second_applied=False
        self.managed=set()
        self.released=False

    def log(self, stage, **values):
        row=dict(time=datetime.now().isoformat(timespec="seconds"), plan=self.plan["id"],
                 sha=self.job["sha"],slot=self.job["slot"],arm=self.arm,stage=stage,**values)
        with self.out.open("a",encoding="utf8") as f:
            f.write(json.dumps(row)+"\n")

    def start(self,x,y,seed):
        if [x,y]!=self.job["xy"] or seed!=self.job["map_id"]:
            raise ValueError("Loaded starting location or seed differs from offline plan")
        state=inspect()
        if self.choice not in rank(state,self.plan["settler_cost"]):
            raise ValueError("Live opening differs from the frozen screen")
        ask(HOOK.replace("CAPX",str(x)).replace("CAPY",str(y)))
        policy="production_first" if self.choice["policy"]=="production_first" else "food_first"
        tile=focus_tile(self.log,policy)
        if not tile or tile["id"]!=self.choice["first"]:
            raise ValueError("First citizen assignment was not confirmed")
        self.managed.add(tile["id"])
        self.log("first_tile",turn=state["turn"],tile=tile["id"])

    def step(self, turn):
        if self.arm=="baseline" or self.released:return
        settler,_=self.metrics()
        if self.second_applied and not settler:return
        state=inspect()
        tiles={t["id"]:t for t in state["tiles"]}
        if settler:
            for idx in self.managed:
                if idx in tiles and tiles[idx]["locked"]:toggle(tiles[idx])
            self.released=True
            return
        if state["population"]<2:return
        chosen=set(self.choice["second"])
        for idx in self.managed-chosen:
            if idx in tiles and tiles[idx]["locked"]:toggle(tiles[idx])
        for idx in sorted(chosen):
            tile=tiles.get(idx)
            if not tile or tile["capacity"]<=0:raise ValueError("Selected tile is unavailable")
            if not tile["locked"]:toggle(tile)
        now=inspect()
        confirmed={t["id"] for t in now["tiles"] if t["locked"] and t["workers"]}
        if not chosen.issubset(confirmed):raise ValueError("Second citizen assignments not confirmed")
        self.managed=chosen
        self.second_applied=True
        self.log("second_tiles",turn=turn,tiles=sorted(chosen))

    def metrics(self):
        return [int(i) or None for i in ask(READ).split("|")]


def run_pairs(plan_path, maps, run):
    plan=json.loads(Path(plan_path).read_text(encoding="utf8"))
    fingerprint={key:value for key,value in plan.items() if key!="id"}
    digest=hashlib.sha256(json.dumps(fingerprint,sort_keys=True).encode()).hexdigest()[:16]
    if plan.get("id")!=digest or plan.get("version")!=1:
        raise ValueError("Screen plan fingerprint or version mismatch")
    out=Path(plan_path).with_name("settler_pairs.jsonl")
    by_sha={m["sha"]:m for m in maps}
    for job in plan["jobs"]:
        if not job["selected"]:continue
        for arm in ("baseline","challenger"):
            previous=[json.loads(line) for line in out.read_text(encoding="utf8").splitlines()] if out.exists() else []
            if any(e["plan"]==plan["id"] and e["sha"]==job["sha"] and e["arm"]==arm and e["stage"]=="endpoint" for e in previous):continue
            trial=Trial(plan,job,arm,out)
            try:
                run(by_sha[job["sha"]],"in_place",trial)
                report_pairs(plan,out)
            except Exception as exc:
                trial.log("failed",error=repr(exc))
                time.sleep(5)
    report_pairs(plan,out)


def report_pairs(plan,out):
    rows=[json.loads(s) for s in out.read_text(encoding="utf8").splitlines()] if out.exists() else []
    results=[]
    for job in plan["jobs"]:
        if not job["selected"]:continue
        pair={r["arm"]:r for r in rows if r["plan"]==plan["id"] and r["sha"]==job["sha"] and r["stage"]=="endpoint"}
        item=dict(slot=job["slot"],completed=list(pair))
        if len(pair)==2:
            for name in ("settler_turn","second_city_turn","cities","score"):
                vals=[pair[a]["development"]["total"] if name=="score" else pair[a][name] for a in ("baseline","challenger")]
                item[name]=dict(baseline=vals[0],challenger=vals[1],delta=round(vals[1]-vals[0],2) if None not in vals else None)
        results.append(item)
    target=out.with_name("settler_comparison.json")
    tmp=target.with_suffix(".tmp")
    tmp.write_text(json.dumps(dict(plan=plan["id"],pairs=results),indent=2),encoding="utf8")
    tmp.replace(target)
