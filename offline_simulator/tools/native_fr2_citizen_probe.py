"""Read-only worker, focus and raw yield capture at the FR2 T1 pre-lock capital."""
from decimal import Decimal
import re

YIELDS = ("FOOD", "PRODUCTION", "GOLD", "SCIENCE", "CULTURE", "FAITH")
PLOTS = (2496, 2497, 2572, 2644, 2645)
NUMBER = re.compile(r"-?\d{1,10}(?:\.\d{1,9})?\Z")

_LUA = """
local function guard()
 local cfg = PlayerConfigurations[0]
 local speed = GameInfo.GameSpeeds[GameConfiguration.GetGameSpeedType()]
 if Game.GetLocalPlayer()~=0 or Game.GetCurrentGameTurn()~=1 or AutoplayManager.IsActive()
  or not cfg or not speed or GameConfiguration.GetRuleSet()~="RULESET_EXPANSION_2"
  or speed.GameSpeedType~="GAMESPEED_ONLINE" or cfg:GetLeaderTypeName()~="LEADER_ELEANOR_FRANCE"
  or tostring(MapConfiguration.GetValue("RANDOM_SEED"))~="956426546"
  or tostring(GameConfiguration.GetValue("GAME_SYNC_RANDOM_SEED"))~="956426545" then
  error("FR2 T1 copy/player/turn guard")
 end
end
local function call(obj,name,arg)
 if not obj or arg==nil then return nil end
 local ok,v=pcall(function() return obj[name](obj,arg) end)
 if ok then return v end
end
local function science()
 local ok,v=pcall(function() return Players[0]:GetTechs():GetScienceYield() end)
 if ok then return v end
end
local function lens(c)
 local ok,v=pcall(function()
  local selected=UI.GetHeadSelectedCity()
  if not selected or selected:GetOwner()~=0 or selected:GetID()~=c:GetID() then return nil end
  local key=CityCommandTypes.PARAM_MANAGE_CITIZEN
  local mode=UI.GetInterfaceModeParameter(key)
  if mode==nil then return nil end
  local result=CityManager.GetCommandTargets(c,CityCommandTypes.MANAGE,{[key]=mode})
  if not result then return nil end
  local rows={}
  local C=CityCommandResults
  local ids, workers, capacity, locked=result[C.PLOTS],result[C.CITIZENS],
   result[C.MAX_CITIZENS],result[C.LOCKED_CITIZENS]
  if type(ids)~="table" or type(workers)~="table" or type(capacity)~="table"
   or type(locked)~="table" then return nil end
  local seen={}
  for i,id in pairs(ids) do
   if type(id)~="number" or seen[id] or type(workers[i])~="number"
    or type(capacity[i])~="number" or type(locked[i])~="number" or #rows>=37 then return nil end
   seen[id]=true
   rows[#rows+1]={id, workers[i], capacity[i], locked[i]}
  end
  if #rows==0 then return nil end
  table.sort(rows,function(a,b) return a[1]<b[1] end)
  return rows
 end)
 if ok then return v end
end
local function bit(v)
 if type(v)=="boolean" then return v and "1" or "0" end
 return "-"
end
local function num(v)
 if type(v)~="number" or v~=v or math.abs(v)>=1e10 then return "-" end
 return string.format("%.9f",v)
end
guard()
local c=Players[0]:GetCities():FindID(65536)
if not c or c:GetX()~=55 or c:GetY()~=34 or c:GetPopulation()~=1 then
 error("FR2 T1 capital not founded")
end
local citizens=c:GetCitizens()
local yields={"FOOD","PRODUCTION","GOLD","SCIENCE","CULTURE","FAITH"}
local rows={"FR2|1|65536"}
for _,name in ipairs(yields) do
 local i=YieldTypes[name]
 rows[#rows+1]=table.concat({name,bit(call(citizens,"IsFavoredYield",i)),
  bit(call(citizens,"IsDisfavoredYield",i)),num(call(c,"GetYield",i))},"|")
end
for _,pid in ipairs({2496,2497,2572,2644,2645}) do
 local plot=Map.GetPlotByIndex(pid)
 if not plot or plot:GetOwner()~=0 then error("FR2 candidate scope changed") end
 local values={pid}
 for _,name in ipairs(yields) do
  values[#values+1]=num(call(plot,"GetYield",YieldTypes[name]))
 end
 rows[#rows+1]=table.concat(values,"|")
end
rows[#rows+1]="EMPIRE_SCIENCE|"..num(science())
local managed=lens(c)
rows[#rows+1]=managed and "LENS|READ" or "LENS|UNAVAILABLE"
for _,w in ipairs(managed or {}) do rows[#rows+1]=table.concat(w,"|") end
guard()
return table.concat(rows,";")
"""


def parse(text):
    if type(text) is not str or len(text) > 2048:
        raise ValueError("invalid bounded citizen response")
    header, *lines = text.strip().split(";")
    base_count = len(YIELDS)+len(PLOTS)
    if header != "FR2|1|65536" or len(lines) < base_count:
        raise ValueError("unexpected citizen capture identity or size")

    def amount(raw):
        if raw == "-":
            return None
        if not NUMBER.fullmatch(raw):
            raise ValueError("invalid raw native yield")
        return Decimal(raw)

    city, focus, tiles = {}, {}, {}
    for name, raw in zip(YIELDS,lines):
        cell = raw.split("|")
        if len(cell)!=4 or cell[0]!=name or any(v not in ("0","1","-") for v in cell[1:3]):
            raise ValueError("unexpected native focus row")
        fav, dis = ({"0":False,"1":True,"-":None}[v] for v in cell[1:3])
        if fav is True and dis is True:
            raise ValueError("contradictory native focus flags")
        focus[name] = {"favored": fav, "disfavored": dis}
        city[name] = amount(cell[3])
    for ident, raw in zip(PLOTS,lines[len(YIELDS):base_count],strict=True):
        plot, *values = raw.split("|")
        if plot!=str(ident) or len(values)!=len(YIELDS):
            raise ValueError("unexpected native plot row")
        tiles[ident] = dict(zip(YIELDS, map(amount,values), strict=True))
    neutral = all(v is False for pair in focus.values() for v in pair.values())
    empire = None
    lens_rows = None
    extra = lines[base_count:]
    if extra:
        if len(extra)<2 or not extra[0].startswith("EMPIRE_SCIENCE|"):
            raise ValueError("missing empire science or lens status")
        empire = amount(extra[0].split("|",1)[1])
        if extra[1]=="LENS|READ":
            if not 1<=len(extra[2:])<=37:
                raise ValueError("invalid citizen lens size")
            lens_rows = {}
            for row in extra[2:]:
                values = row.split("|")
                if len(values)!=4 or not all(re.fullmatch(r"[0-9]{1,6}",x) for x in values):
                    raise ValueError("invalid citizen lens row")
                pid, assigned, capacity, locked = map(int,values)
                if pid in lens_rows or not 0<=locked<=assigned<=capacity:
                    raise ValueError("inconsistent citizen lens row")
                lens_rows[pid] = dict(assigned=assigned, capacity=capacity, locked=locked)
        elif extra[1]!="LENS|UNAVAILABLE" or len(extra)!=2:
            raise ValueError("unexpected citizen lens payload")
    complete = lens_rows is not None and set(PLOTS).issubset(lens_rows)
    # Retain all returned slots for diagnosis, including potential center/specialist
    # rows. Do not infer that zero locks means default if focus or scope is unknown.
    return dict(turn=1, city_id=65536, city_yields=city, empire_science=empire,
                plot_yields=tiles, focus=focus, managed_plots=lens_rows,
                neutral_focus_verified=neutral, worker_lock_state_verified=complete)


def capture(read):
    """Receive an authorized InGame reader. No game advancement or mutation."""
    a,b = parse(read(_LUA)),parse(read(_LUA))
    if a != b:
        raise ValueError("citizen capture changed across repeated observations")
    return a


def main():
    import argparse
    import json
    from pathlib import Path
    import socket

    from check_capital import discover, query

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("choose a new output file")
    with socket.create_connection(("127.0.0.1",4318),timeout=6) as sock:
        with sock.makefile("rwb") as stream:
            ingame = discover(stream)["InGame"]
            report = capture(lambda lua:query(stream, ingame, lua))
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(report,f,default=str,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
