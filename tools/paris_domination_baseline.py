"""Run one original-game AI baseline on the verified Paris test save."""
import json
import time
from datetime import datetime
from pathlib import Path
from paris_pair_test import ask

OUT = Path("runs/paris-domination-baseline")
READ = """
local seed=MapConfiguration.GetValue("RANDOM_SEED")
local speed=GameInfo.GameSpeeds[GameConfiguration.GetGameSpeedType()].GameSpeedType
local team,kind=Game.GetWinningTeam()
local victory=kind and GameInfo.Victories[kind]
return table.concat({seed,speed,GameConfiguration.GetRuleSet(),Game.GetCurrentGameTurn(),
    tostring(AutoplayManager.IsActive()),Players[0]:GetCities():GetCount(),tostring(team),
    tostring(victory and victory.VictoryType),PlayerConfigurations[0]:GetTeam(),Game.GetLocalPlayer()},"|")
"""


def write(stage, **data):
    with (OUT/"events.jsonl").open("a",encoding="utf8") as f:
        f.write(json.dumps(dict(time=datetime.now().isoformat(timespec="seconds"),stage=stage,**data))+"\n")


def run():
    last_turn = None
    last_progress = time.monotonic()
    requested = False
    while time.monotonic()-last_progress < 240:
        try:
            raw = ask(READ)
        except (OSError, RuntimeError):
            time.sleep(5)
            continue
        seed,speed,rules,turn,active,cities,winner,victory,own_team,player=raw.split("|")
        if (seed,speed,rules)!=("-969945420","GAMESPEED_ONLINE","RULESET_EXPANSION_2"):
            raise ValueError("Unexpected game configuration")
        turn=int(turn)
        if last_turn is None and (turn!=1 or player!="0"):
            raise ValueError("Start at the original Paris opening")
        if turn!=last_turn:
            write("progress",turn=turn,cities=int(cities),autoplay=active=="true")
            last_turn=turn
            last_progress=time.monotonic()
        if winner!="nil":
            result=None if victory=="nil" else int(winner==own_team and victory=="VICTORY_CONQUEST")
            write("terminal",winner=winner,victory=victory,result=result,turn=turn)
            return
        if not requested:
            ask('AutoplayManager.SetReturnAsPlayer(0) AutoplayManager.SetObserveAsPlayer(PlayerTypes.OBSERVER) AutoplayManager.SetTurns(500) AutoplayManager.SetActive(true) return "requested"')
            requested=True
        elif active=="false" and turn>1:
            write("stopped_without_terminal",turn=turn,result=None)
            return
        time.sleep(5)
    raise TimeoutError("No verified turn progress for four minutes")


if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    try:
        run()
    except Exception as exc:
        write("interrupted",error=str(exc),result=None)
        raise
