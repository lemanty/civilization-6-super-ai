"""Read-only FR2 warrior view/path proposal. Never dispatch any game action."""
import argparse
import json
import socket
from pathlib import Path

from check_capital import discover, query

SLOT = "RL60_FR2_3B8617A6"
MAP_ID = "956426546/956426545"
WIDTH, HEIGHT = 74, 46
LEADER = "LEADER_ELEANOR_FRANCE"
RULESET = "RULESET_EXPANSION_2"
SPEED = "GAMESPEED_ONLINE"

LUA = """
local function guard()
 local cfg=PlayerConfigurations[0]
 if Game.GetLocalPlayer()~=0 or Game.GetCurrentGameTurn()~=@TURN@
  or AutoplayManager.IsActive() or not cfg
  or tostring(MapConfiguration.GetValue("RANDOM_SEED"))~="956426546"
  or tostring(GameConfiguration.GetValue("GAME_SYNC_RANDOM_SEED"))~="956426545"
  or GameConfiguration.GetRuleSet()~="RULESET_EXPANSION_2"
  or GameInfo.GameSpeeds[GameConfiguration.GetGameSpeedType()].GameSpeedType~="GAMESPEED_ONLINE"
  or cfg:GetLeaderTypeName()~="LEADER_ELEANOR_FRANCE" then error("FR2 identity/turn guard") end
end
guard()
local w,h=Map.GetGridSize()
local count=Map.GetPlotCount()
if w~=74 or h~=46 or count~=3404 then error("FR2 grid mismatch") end
local vis=PlayersVisibility[0]
local u=Players[0]:GetUnits():FindID(@UID@)
if not u or GameInfo.Units[u:GetType()].UnitType~="UNIT_WARRIOR" then error("warrior missing") end
local x,y,ap=u:GetX(),u:GetY(),u:GetMovesRemaining()
local origin=Map.GetPlot(x,y):GetIndex()
local rows={}
local function row(...) local a={...}; for i,v in ipairs(a) do a[i]=tostring(v) end; rows[#rows+1]=table.concat(a,"|") end
row("H",Game.GetCurrentGameTurn(),Game.GetLocalPlayer(),w,h,u:GetID(),x,y,ap,origin)
-- Compact payload: low-order bit in each hexadecimal digit is the first plot.
local packed,revealed={},{}
for base=0,count-1,4 do
 local digit,ever,m=0,0,1
 for id=base,math.min(base+3,count-1) do
  local p=Map.GetPlotByIndex(id)
  if vis:IsVisible(p:GetX(),p:GetY()) then digit=digit+m end
  if vis:IsRevealed(p:GetX(),p:GetY()) then ever=ever+m end
  m=2*m
 end
 packed[#packed+1]=string.format("%x",digit)
 revealed[#revealed+1]=string.format("%x",ever)
end
row("V",table.concat(packed))
row("R",table.concat(revealed))
local fixed={}
for _,v in Players[0]:GetUnits():Members() do
 if v:GetID()~=u:GetID() then
  fixed[#fixed+1]=table.concat({"u",v:GetID(),v:GetType(),v:GetX(),v:GetY(),v:GetMovesRemaining()},",")
 end
end
for _,c in Players[0]:GetCities():Members() do
 fixed[#fixed+1]=table.concat({"c",c:GetID(),c:GetX(),c:GetY(),c:GetPopulation()},",")
end
table.sort(fixed)
row("F",table.concat(fixed,"/"))
for d=0,5 do
 local p=Map.GetAdjacentPlot(x,y,d)
 -- Neither path queries nor terrain metadata for hidden adjacent plots.
 if p and vis:IsVisible(p:GetX(),p:GetY()) then
  local can=false
  local direct=false
  local t0,t1="-","-"
  local occupied=#(Units.GetUnitsInPlot(p) or {})
  if ap>0 and not p:IsWater() and not p:IsImpassable() then
   local arg={[UnitOperationTypes.PARAM_X]=p:GetX(),[UnitOperationTypes.PARAM_Y]=p:GetY()}
   can=UnitManager.CanStartOperation(u,UnitOperationTypes.MOVE_TO,nil,arg)==true
   if can then
    local path=UnitManager.GetMoveToPathEx(u,p:GetIndex())
    local ids,turns=path and path.plots,path and path.turns
    if ids and turns and #ids==2 and #turns==2 and
       ids[1]==origin and ids[2]==p:GetIndex() and
       type(turns[1])=="number" and type(turns[2])=="number" then
       direct,t0,t1=true,turns[1],turns[2]
    end
   end
  end
  row("E",d,p:GetIndex(),p:GetX(),p:GetY(),occupied,can,direct,t0,t1)
 end
end
guard()
if u:GetX()~=x or u:GetY()~=y or u:GetMovesRemaining()~=ap then error("warrior changed during sample") end
return table.concat(rows,";")
"""


def _bounded(value, lower, upper):
    if type(value) is not int or not lower <= value <= upper:
        raise ValueError("integer out of FR2 probe bounds")
    return value


def request(turn, uid):
    return LUA.replace("@TURN@", str(_bounded(turn, 1, 60))).replace(
        "@UID@", str(_bounded(uid, 0, 2**31 - 1)))


def _flag(raw):
    if raw not in ("true", "false"):
        raise ValueError("invalid flag")
    return raw == "true"


def parse(raw, *, turn, uid):
    count = WIDTH * HEIGHT
    h, v, *edges = [r.split("|") for r in raw.strip().split(";")]
    if len(h) != 10 or h[0] != "H" or len(v) != 2 or v[0] != "V":
        raise ValueError("missing FR2 header or sight")
    got_turn, player, w, height, unit, x, y, ap, origin = map(int, h[1:])
    if (got_turn, player, w, height, unit) != (turn, 0, WIDTH, HEIGHT, uid):
        raise ValueError("FR2 probe identity mismatch")
    _bounded(x, 0, w - 1)
    _bounded(y, 0, height - 1)
    _bounded(ap, 0, 32)
    if origin != x + y * w:
        raise ValueError("warrior origin mismatch")
    def bitmap(bits):
        if len(bits) != (count + 3)//4 or any(ch not in "0123456789abcdef" for ch in bits):
            raise ValueError("truncated or invalid visibility bitmap")
        return {i for i in range(count) if int(bits[i//4], 16) & (1 << (i%4))}
    seen = bitmap(v[1])
    revealed, fixed = None, None
    # Keep old schema fixtures readable; paired calibration requires both fields.
    if len(edges) >= 2 and edges[0][0] == "R" and edges[1][0] == "F":
        r, f, *edges = edges
        if len(r) != 2 or len(f) != 2:
            raise ValueError("invalid paired observation fields")
        revealed = bitmap(r[1])
        fixed = f[1].split("/") if f[1] else []
        if not seen <= revealed:
            raise ValueError("visible plots must also be explored")
    if origin not in seen:
        raise ValueError("warrior is outside recorded visibility")
    routes, dirs, targets = [], set(), set()
    for r in edges:
        if len(r) != 10 or r[0] != "E":
            raise ValueError("invalid route row")
        d, target, tx, ty, occupied = map(int, r[1:6])
        _bounded(d, 0, 5)
        _bounded(tx, 0, w - 1)
        _bounded(ty, 0, height - 1)
        _bounded(occupied, 0, 1000)
        if target == origin or target != tx + ty*w or target not in seen or d in dirs or target in targets:
            raise ValueError("hidden, nonunique or mismatched path target")
        can, direct = map(_flag, r[6:8])
        if can and ap == 0 or direct and not can:
            raise ValueError("contradictory native movement proposal")
        if direct:
            start, end = map(int, r[8:10])
            if start < 0 or end < start:
                raise ValueError("invalid path turns")
        elif r[8:10] == ["-","-"]:
            start, end = None, None
        else:
            raise ValueError("unverified path times")
        dirs.add(d)
        targets.add(target)
        routes.append(dict(native_direction=d, target=target, xy=[tx,ty],
            units_present=occupied, can_request=can, two_plot_path=direct,
            path_turns=[start,end] if direct else None, same_turn_quote=direct and start == end,
            ap_cost=None, executed=False))
    return dict(schema="civ6-native-fr2-warrior-sight-v1", slot=SLOT, map_id=MAP_ID,
                ruleset=RULESET, game_speed=SPEED, leader=LEADER, player=0, turn=turn,
                warrior=dict(id=unit, plot=origin, xy=[x,y], moves_remaining=ap),
                visible_plot_ids=sorted(seen), revealed_plot_ids=sorted(revealed) if revealed is not None else None,
                fixed_actors=fixed, adjacent=routes,
                live_mod_manifest_verified=False,
                limitations=["native path quotes only; no executed edge or exact AP cost",
                             "whole-player visibility, not isolated warrior contribution",
                             "no hidden terrain or movement operations"])


def capture(read, *, turn, uid):
    cmd = request(turn, uid)
    first = parse(read(cmd), turn=turn, uid=uid)
    if first != parse(read(cmd), turn=turn, uid=uid):
        raise ValueError("FR2 observation drift; no stable sample")
    return first


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--turn", type=int, required=True)
    parser.add_argument("--warrior-id", type=int, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        request(args.turn, args.warrior_id)  # Reject invalid CLI input before connecting.
        with socket.create_connection(("127.0.0.1",4318),timeout=6) as sock:
            with sock.makefile("rwb") as stream:
                ingame = discover(stream)["InGame"]
                result = capture(lambda lua:query(stream,ingame,lua),
                                 turn=args.turn, uid=args.warrior_id)
        out = json.dumps(result, indent=2, allow_nan=False)
        if args.output:
            with args.output.open("x",encoding="utf-8") as fp:
                fp.write(out+"\n")
        else:
            print(out)
    except (ValueError, RuntimeError, OSError) as exc:
        parser.exit(2,f"FR2 read-only warrior sample unavailable: {exc}\n")


if __name__ == "__main__":
    main()
