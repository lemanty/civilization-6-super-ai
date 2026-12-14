from contextlib import ExitStack
import json
import socket
import sys
import time
from pathlib import Path
from check_capital import CAPITAL, SUBMIT, VERIFY, discover, query

PARENT = "Civ6RL_Paris_969945420_T1_pair01"
OUTPUT = Path("runs/paris-pair01")
OUTPUT.mkdir(parents=True, exist_ok=True)
STATUS = """
local p=Players[0]
local s={Game.GetCurrentGameTurn(),tostring(AutoplayManager.IsActive()),Game.GetLocalPlayer()}
for _,c in p:GetCities():Members() do
    table.insert(s,table.concat({c:GetOriginalOwner(),c:GetX(),c:GetY(),c:GetPopulation()},","))
end
table.insert(s,"units")
for _,u in p:GetUnits():Members() do table.insert(s,GameInfo.Units[u:GetType()].UnitType) end
return table.concat(s,"|")
"""


def ask(body, context="InGame"):
    for attempt in range(3):
        with ExitStack() as stack:
            try:
                sock = stack.enter_context(socket.create_connection(("127.0.0.1",4318),timeout=10))
                stream = stack.enter_context(sock.makefile("rwb"))
                state = discover(stream)[context]
            except (ConnectionError, TimeoutError):
                if attempt == 2:
                    raise
                time.sleep(.5 * (attempt + 1))
                continue
            return query(stream,state,body).strip()


def read_state(body, context="InGame"):
    """Retry only read-only observations after a temporary tuner disconnect."""
    for delay in (0, .5, 1, 2):
        time.sleep(delay)
        try:
            return ask(body, context)
        except OSError:
            if delay==2:
                raise


def snapshot():
    head, units = read_state(STATUS).split("|units")
    turn, active, player, *cities = head.split("|")
    return dict(turn=int(turn), autoplay=active=="true", player=int(player),
                cities=[list(map(int,c.split(","))) for c in cities],units=units.strip("|").split("|"))


def log(action, stage, **fields):
    with (OUTPUT / "events.jsonl").open("a", encoding="utf8") as out:
        out.write(json.dumps(dict(action=action,stage=stage,**fields))+"\n")


def wait_until(predicate, seconds):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        try:
            state=snapshot()
        except (OSError, RuntimeError, ValueError):
            time.sleep(1)
            continue
        if predicate(state):
            return state
        time.sleep(0.4)
    raise TimeoutError("Timeout waiting for game state")


def branch(action):
    current=snapshot()
    if current["autoplay"]:
        raise ValueError("Wait for previous run to finish")
    print("Reload",action,flush=True)
    load='local f={Name="%s",Location=SaveLocations.LOCAL_STORAGE,Type=SaveTypes.SINGLE_PLAYER,Directory=SaveDirectories.DEFAULT,IsAutosave=false,IsQuicksave=false} return tostring(Network.LoadGame(f,ServerType.SERVER_TYPE_NONE))' % PARENT
    ask(load)
    time.sleep(3)
    wait_until(lambda s:s["turn"]==1 and s["player"]==0,100)
    key=ask(CAPITAL+'return table.concat({GameConfiguration.GetValue("GAME_SYNC_RANDOM_SEED"),MapConfiguration.GetValue("RANDOM_SEED"),city:GetX(),city:GetY(),queue:GetSize(),city:GetID()},"|")')
    assert key=="-969945421|-969945420|65|37|0|65536",key
    command=(SUBMIT % (0,1,65536)).replace('{"UNIT_SCOUT", "UNIT_SLINGER", "UNIT_WARRIOR", "UNIT_BUILDER"}','{"'+action+'"}')
    assert ask(CAPITAL+command)==action
    time.sleep(.4)
    assert ask(CAPITAL+VERIFY%(0,65536,1),"GameCore_Tuner")==action
    log(action,"confirmed",parent=PARENT)
    state=snapshot()
    while action not in state["units"] and state["turn"]<=6:
        turn=state["turn"]
        ask('UI.RequestAction(ActionTypes.ACTION_ENDTURN,{REASON="UserForced"}) return "requested"')
        state=wait_until(lambda s:s["turn"]>turn,35)
        log(action,"production",**state)
    assert action in state["units"],state
    print("Produced",action,state["turn"],flush=True)
    ask(f'AutoplayManager.SetReturnAsPlayer(0) AutoplayManager.SetObserveAsPlayer(PlayerTypes.OBSERVER) AutoplayManager.SetTurns({51-state["turn"]}) AutoplayManager.SetActive(true) return "requested"')
    state=wait_until(lambda s:s["turn"]>=50 and not s["autoplay"] and s["player"]==0,600)
    log(action,"endpoint",**state)
    print("Endpoint",state,flush=True)


if __name__=="__main__":
    for choice in sys.argv[1:]:
        if choice not in ("UNIT_SCOUT","UNIT_SLINGER"):
            raise ValueError(choice)
        branch(choice)
