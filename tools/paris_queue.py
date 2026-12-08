"""Compare verified capital openings at the start of turn 60."""
import argparse
import json
import msvcrt
import time
from datetime import datetime
from pathlib import Path

from check_capital import CAPITAL, SUBMIT, VERIFY
from opening_score import measure
from opening_support import support, place_development_district
from paris_domination_baseline import READ
from paris_pair_test import PARENT, ask, snapshot, wait_until

OUT = Path("runs/paris-opening-t60")
LOG = OUT / "events.jsonl"
PILOT = Path("runs/paris-domination-baseline/events.jsonl")


def record(stage, **fields):
    with LOG.open("a", encoding="utf8") as stream:
        stream.write(json.dumps(dict(time=datetime.now().isoformat(timespec="seconds"),
                                     stage=stage, **fields))+"\n")


def events(path):
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines() if line]


def produce_expansion_choice(choice, state, food_lock=None, audit_tiles=False):
    # Compare both routes at the same decision where a settler is legal.
    def allowed(unit):
        return ask(CAPITAL+f'local h=GameInfo.Units["{unit}"].Hash local p={{}} p[CityOperationTypes.PARAM_UNIT_TYPE]=h return tostring(queue:GetSize()==0 and queue:CanProduce(h,true) and CityManager.CanStartOperation(city,CityOperationTypes.BUILD,p,true))')=="true"

    while state["turn"]<25:
        if allowed("UNIT_SETTLER"):
            if food_lock:
                from citizen_tiles import toggle, inspect
                current=next((p for p in inspect()["tiles"] if p["id"]==food_lock["id"]),None)
                if current and current["locked"]>0:
                    toggle(current)
                food_lock=None
            selected=choice
        else:
            selected="UNIT_SCOUT"
        turn=state["turn"]
        count=state["units"].count(selected)
        if not allowed(selected):
            raise RuntimeError("Expansion route has no verified legal production")
        support(selected,"GOVERNOR_THE_RESOURCE_MANAGER",record)
        city_id=int(ask(CAPITAL+"return city:GetID()"))
        command=(SUBMIT%(0,turn,city_id)).replace('{"UNIT_SCOUT", "UNIT_SLINGER", "UNIT_WARRIOR", "UNIT_BUILDER"}','{"'+selected+'"}')
        if ask(CAPITAL+command)!=selected:
            raise RuntimeError("Expansion production failed")
        time.sleep(.5)
        if ask(CAPITAL+VERIFY%(0,city_id,turn),"GameCore_Tuner")!=selected:
            raise RuntimeError("Expansion queue mismatch")
        if audit_tiles:
            from citizen_tiles import inspect
            record("citizen_snapshot",**inspect())
        record("expansion_queued",unit=selected,turn=turn,policy=choice)
        while state["units"].count(selected)<=count:
            turn=state["turn"]
            if turn>=30:
                raise RuntimeError("Expansion production timed out")
            ask('UI.RequestAction(ActionTypes.ACTION_ENDTURN,{REASON="UserForced"}) return true')
            state=wait_until(lambda s:s["turn"]>turn,45)
            if audit_tiles:
                record("citizen_snapshot",**inspect())
        record("expansion_produced",unit=selected,turn=state["turn"],policy=choice)
        if selected==choice:
            return state
    raise RuntimeError("No legal expansion comparison before turn 25")


def play(action, posture, view=None, expansion=None, faith_route=False, mounted=False, citizen_policy=None):
    old_auto = ask("return tostring(Automation.IsAutoStartEnabled())")
    try:
        ask('Automation.SetAutoStartEnabled(true) return tostring(Automation.IsAutoStartEnabled())')
        spec = 'Name="%s",Location=SaveLocations.LOCAL_STORAGE,Type=SaveTypes.SINGLE_PLAYER,Directory=SaveDirectories.DEFAULT,IsAutosave=false,IsQuicksave=false' % PARENT
        ask("return tostring(Network.LoadGame({"+spec+"},ServerType.SERVER_TYPE_NONE))")
        time.sleep(4)
        wait_until(lambda s: s["turn"]==1 and s["player"]==0,150)
    finally:
        if old_auto in ("true","false"):
            ask("Automation.SetAutoStartEnabled("+old_auto+") return true")
    key=ask(CAPITAL+'return table.concat({GameConfiguration.GetValue("GAME_SYNC_RANDOM_SEED"),MapConfiguration.GetValue("RANDOM_SEED"),GameConfiguration.GetRuleSet(),GameInfo.GameSpeeds[GameConfiguration.GetGameSpeedType()].GameSpeedType,city:GetX(),city:GetY(),queue:GetSize(),city:GetID()},"|")')
    if key!="-969945421|-969945420|RULESET_EXPANSION_2|GAMESPEED_ONLINE|65|37|0|65536":
        raise RuntimeError("Opening mismatch: "+key)
    if view is None:
        pref=OUT/"selected_view.json"
        view=json.loads(pref.read_text())["view"] if pref.exists() else "2D"
    if view is not None:
        if view not in ("2D","3D"):
            raise ValueError(view)
        ask(f"UI.SetWorldRenderView(WorldRenderView.VIEW_{view}) return true")
        for _ in range(20):
            if ask(f"return tostring(UI.GetWorldRenderView()==WorldRenderView.VIEW_{view})")=="true":
                break
            time.sleep(.15)
        else:
            raise RuntimeError("Requested render mode not confirmed")
        record("view_verified",view=view)
    if faith_route:
        import faith_opening as faith
        identity=faith.profile()
        if identity["civilization"]!="CIVILIZATION_FRANCE" or identity["leader"]!="LEADER_ELEANOR_FRANCE":
            raise RuntimeError("Wrong civilization for Paris faith pilot")
        record("faith_profile",**identity)
        target=faith.research()
        time.sleep(.4)
        if ask("return Players[0]:GetTechs():GetResearchingTech()")!=target:
            raise RuntimeError("Astrology research not confirmed")
    if expansion or faith_route:
        support(action,"GOVERNOR_THE_EDUCATOR" if faith_route else "GOVERNOR_THE_RESOURCE_MANAGER",record)
    if mounted:
        import mounted_opening as cavalry
        ask('local t=GameInfo.Technologies.TECH_ANIMAL_HUSBANDRY UI.RequestPlayerOperation(0,PlayerOperations.RESEARCH,{[PlayerOperations.PARAM_TECH_TYPE]=t.Hash,[PlayerOperations.PARAM_INSERT_MODE]=PlayerOperations.VALUE_EXCLUSIVE}) return true')
    food_lock=None
    if citizen_policy:
        from citizen_tiles import inspect,focus_tile
        if citizen_policy in ("food_first","production_first"):
            food_lock=focus_tile(record,citizen_policy)
        else:
            record("citizen_snapshot",**inspect())
    starting_count=snapshot()["units"].count(action)
    command=(SUBMIT % (0,1,65536)).replace('{"UNIT_SCOUT", "UNIT_SLINGER", "UNIT_WARRIOR", "UNIT_BUILDER"}','{"'+action+'"}')
    if ask(CAPITAL+command)!=action:
        raise RuntimeError("Production submission failed")
    time.sleep(.5)
    if ask(CAPITAL+VERIFY%(0,65536,1),"GameCore_Tuner")!=action:
        raise RuntimeError("Queue verification failed")
    record("confirmed",action=action,parent=PARENT)
    state=snapshot()
    while state["units"].count(action)<=starting_count:
        turn=state["turn"]
        if turn>6:
            raise RuntimeError("Unit did not complete")
        ask('UI.RequestAction(ActionTypes.ACTION_ENDTURN,{REASON="UserForced"}) return true')
        state=wait_until(lambda s:s["turn"]>turn,45)
        if citizen_policy:
            record("citizen_snapshot",**inspect())
    record("produced",action=action,turn=state["turn"])
    if faith_route:
        state=faith.prepare(record)
    if expansion:
        state=produce_expansion_choice(expansion,state,food_lock,citizen_policy is not None)
        place_development_district(record)
    if mounted:
        cavalry.checkpoint(record)
    second_city_seen=None
    war_probe = """
local d=Players[0]:GetDiplomacy()
local targets={}
for _,other in ipairs(PlayerManager.GetAliveMajors()) do
    local id=other:GetID()
    if id~=0 and d:HasMet(id) then
        if d:IsAtWarWith(id) then return "war|"..id end
        if d:CanDeclareWarOn(id) then table.insert(targets,id) end
    end
end
table.sort(targets)
local id=targets[1]
if id and %s then
    d:DeclareWarOn(id, WarTypes.SURPRISE_WAR, true)
    return "requested|"..id
end
return "peace"
"""
    engaged=False
    last_war=None
    ask(f"AutoplayManager.SetReturnAsPlayer(0) AutoplayManager.SetObserveAsPlayer(PlayerTypes.OBSERVER) AutoplayManager.SetTurns({min(3,60-state['turn']) if mounted else min(6,60-state['turn']) if faith_route else 60-state['turn']}) AutoplayManager.SetActive(true) return true")
    last=None
    progress=time.monotonic()
    while time.monotonic()-progress<240:
        time.sleep(5)
        try:
            seed,speed,rules,turn,active,cities,winner,victory,team,_=ask(READ).split("|")
        except (OSError,RuntimeError):
            continue
        if (seed,speed,rules)!=("-969945420","GAMESPEED_ONLINE","RULESET_EXPANSION_2"):
            raise RuntimeError("Game changed")
        if turn!=last:
            record("progress",action=action,turn=int(turn),cities=int(cities))
            last=turn
            progress=time.monotonic()
        if expansion and second_city_seen is None and int(cities)>=2:
            found=ask("local t=9999 for _,c in Players[0]:GetCities():Members() do if c:GetOriginalOwner()==0 and (c:GetX()~=65 or c:GetY()~=37) then local ok,v=pcall(function() return c:GetGameTurnFounded() end) if ok and type(v)=='number' then t=math.min(t,v) else t=math.min(t,Game.GetCurrentGameTurn()) end end end return t")
            if int(found)!=9999:
                second_city_seen=int(turn)
                record("second_city_observed",turn=int(turn),founded_or_first_seen=int(found),policy=expansion)
        war_start=12 if posture=="proactive_t12" else 20
        if war_start<=int(turn)<60:
            proactive=posture.startswith("proactive") and not engaged
            try:
                war=ask(war_probe % ("true" if proactive else "false"),"GameCore_Tuner")
            except OSError as exc:
                record("connection_retry",turn=int(turn),error=str(exc))
                continue
            if war.startswith("war|"):
                engaged=True
            if war!=last_war:
                record("war_status",posture=posture,action=action,turn=int(turn),status=war)
                last_war=war
        if active=="false" and int(turn) in (58,59) and winner=="nil":
            # The engine can return control a turn early at the observer boundary.
            # Read back each missing turn; never substitute a turn-61 measurement.
            cur=snapshot()
            if cur["turn"]==int(turn) and cur["player"]==0 and not cur["autoplay"]:
                record("endpoint_alignment",turn=cur["turn"],action=action)
                ask('UI.RequestAction(ActionTypes.ACTION_ENDTURN,{REASON="UserForced"}) return true')
                wait_until(lambda current:current["turn"]>int(turn),45)
            continue
        if mounted and active=="false" and state["turn"]<int(turn)<60:
            ask('local t=GameInfo.Technologies.TECH_HORSEBACK_RIDING local tech=Players[0]:GetTechs() if tech:HasTech(GameInfo.Technologies.TECH_ANIMAL_HUSBANDRY.Index) and not tech:HasTech(t.Index) and tech:GetResearchingTech()~=t.Index then UI.RequestPlayerOperation(0,PlayerOperations.RESEARCH,{[PlayerOperations.PARAM_TECH_TYPE]=t.Hash,[PlayerOperations.PARAM_INSERT_MODE]=PlayerOperations.VALUE_EXCLUSIVE}) end return true')
            cavalry.checkpoint(record)
            state=snapshot()
            ask(f"AutoplayManager.SetTurns({min(3,60-int(turn))}) AutoplayManager.SetActive(true) return true")
            continue
        if faith_route and active=="false" and state["turn"]<int(turn)<60:
            support(None,"GOVERNOR_THE_EDUCATOR",record)
            faith.checkpoint(record,int(turn))
            place_development_district(record)
            state=snapshot()
            ask(f"AutoplayManager.SetTurns({min(6,60-int(turn))}) AutoplayManager.SetActive(true) return true")
            continue
        if active=="false" and int(turn)==60:
            if view and ask(f"return tostring(UI.GetWorldRenderView()==WorldRenderView.VIEW_{view})")!="true":
                raise RuntimeError("Render mode changed during timed run")
            final=snapshot()
            if final["turn"]!=60:
                raise RuntimeError("Endpoint moved before verification")
            cities=final["cities"]
            kept=any(c[:3]==[0,65,37] for c in cities)
            founded=sum(c[0]==0 for c in cities)
            record("opening_endpoint",action=action,turn=60,development=measure(),citizen_policy=citizen_policy,mounted=mounted,faith_route=faith_route,faith_state=faith.profile() if faith_route else None,capital_held=kept,
                   self_founded=founded,total_population=sum(c[3] for c in cities),
                   posture=posture,expansion=expansion,observed_war=engaged,foreign_cities_held=sum(c[0]!=0 for c in cities),
                   units=final["units"],result=int(kept and founded>=2))
            return
        if winner!="nil" or int(turn)>60 or (active=="false" and int(turn)>state["turn"]):
            raise RuntimeError(f"Unexpected endpoint: turn={turn}, active={active}, winner={winner}, victory={victory}")
    raise TimeoutError("No verified turn progress")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--after-pid",type=int,help="Wait for the current collector before using the game")
    args=parser.parse_args()
    if args.after_pid:
        import ctypes
        kernel=ctypes.windll.kernel32
        handle=kernel.OpenProcess(0x00100000,False,args.after_pid)
        if handle:
            try:
                if kernel.WaitForSingleObject(handle,0xFFFFFFFF)!=0:
                    raise RuntimeError("Unable to verify previous collector exit")
            finally:
                kernel.CloseHandle(handle)
        prior=events(LOG)
        if prior[-1]["stage"]!="batch_complete":
            raise RuntimeError("Previous batch needs recovery before the next experiment")
    OUT.mkdir(parents=True,exist_ok=True)
    with (OUT/"queue.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        record("queue_started",experiment="paris-opening-t60-v1")
        # One matched slinger control for three earlier, proactive openings.
        routes=[("proactive","UNIT_SCOUT"),("proactive_t12","UNIT_SLINGER"),("default","UNIT_SLINGER"),
                ("proactive_t12","UNIT_WARRIOR"),("proactive_t12","UNIT_SCOUT")]
        for posture,action in routes:
            if any(e.get("action")==action and e.get("posture")==posture
                   and e["stage"]=="opening_endpoint" for e in events(LOG)):
                continue
            record("loading",action=action,posture=posture)
            settings=OUT/"selected_view.json"
            view=json.loads(settings.read_text())["view"] if settings.exists() else None
            play(action,posture,view)
        record("batch_complete")


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        record("blocked",error=str(exc))
        raise
