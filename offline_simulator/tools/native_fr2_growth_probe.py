"""Read-only FR2 growth and amenity projection on the two-city disposable copy."""
from decimal import Decimal
import re

from headless_growth_readback import GrowthReadback

CITY_IDS = (65536, 131073)
FIELDS = (
    "stock", "surplus", "overall_growth", "happiness_growth",
    "happiness_nonfood", "housing_growth", "occupation_growth",
    "other_growth", "housing", "amenities", "required_amenities",
)
DECIMAL = re.compile(r"-?\d{1,12}(?:\.\d{1,9})?\Z")

_LUA = """
local function guard()
 local cfg = PlayerConfigurations[0]
 local speed = GameInfo.GameSpeeds[GameConfiguration.GetGameSpeedType()]
 if Game.GetLocalPlayer()~=0 or Game.GetCurrentGameTurn()~=%d
  or AutoplayManager.IsActive() or not cfg or not speed
  or tostring(MapConfiguration.GetValue("RANDOM_SEED"))~="956426546"
  or tostring(GameConfiguration.GetValue("GAME_SYNC_RANDOM_SEED"))~="956426545"
  or GameConfiguration.GetRuleSet()~="RULESET_EXPANSION_2"
  or speed.GameSpeedType~="GAMESPEED_ONLINE"
  or cfg:GetLeaderTypeName()~="LEADER_ELEANOR_FRANCE" then
   error("FR2 copy/player/turn guard")
 end
end
local function num(g, method)
 local ok,v=pcall(function() return g[method](g) end)
 if not ok or type(v)~="number" or v~=v or math.abs(v)>=1e12 then return "-" end
 return string.format("%%.9f",v)
end
guard()
local rows={tostring(Game.GetCurrentGameTurn())}
for _,c in Players[0]:GetCities():Members() do
 local g=c:GetGrowth()
 rows[#rows+1]=table.concat({c:GetID(),c:GetX(),c:GetY(),c:GetPopulation(),
  num(g,"GetFood"),num(g,"GetFoodSurplus"),num(g,"GetOverallGrowthModifier"),
  num(g,"GetHappinessGrowthModifier"),num(g,"GetHappinessNonFoodYieldModifier"),
  num(g,"GetHousingGrowthModifier"),num(g,"GetOccupationGrowthModifier"),
  num(g,"GetOtherGrowthModifier"),num(g,"GetHousing"),num(g,"GetAmenities"),
  num(g,"GetAmenitiesNeeded")},"|")
end
guard()
return table.concat(rows,";")
"""
# City coordinates are fixed in the observed FR2 copy, not used to simulate.
_POSITIONS = {65536: (55, 34), 131073: (54, 38)}


def request(turn):
    if type(turn) is not int or turn not in (16, 17):
        raise ValueError("only archived FR2 two-city T16/T17 boundary")
    return _LUA % turn


def parse(text, turn):
    request(turn)
    if not isinstance(text, str) or len(text) > 2048:
        raise ValueError("invalid bounded probe response")
    header, *rows = text.strip().split(";")
    if header != str(turn) or len(rows) != len(CITY_IDS):
        raise ValueError("unexpected turn or city roster")
    data = {}
    for line in rows:
        parts = line.split("|")
        if len(parts) != 4 + len(FIELDS) or any(not p.isascii() or not p.isdecimal() for p in parts[:4]):
            raise ValueError("malformed city row")
        cid, x, y, pop = map(int, parts[:4])
        if cid in data or _POSITIONS.get(cid) != (x,y) or not 1 <= pop <= 99:
            raise ValueError("unexpected FR2 city identity")
        row = {}
        for field, raw in zip(FIELDS,parts[4:]):
            if raw == "-":
                row[field] = None
            elif DECIMAL.fullmatch(raw):
                row[field] = Decimal(raw)
            else:
                raise ValueError("invalid city growth value")
        data[cid] = {"population":pop, **row}
    return dict(sorted(data.items()))


def capture(read, turn):
    """Pass an authorized read-only InGame query function; never advance or save."""
    lua = request(turn)
    a = parse(read(lua),turn)
    b = parse(read(lua),turn)
    if a != b:
        raise ValueError("growth observation drifted during readback")
    return a


def as_readback(row, *, turn, city_id, gross_food_milli, confirmed_zero_other_credits=False):
    """Convert for comparison only after the caller independently confirms ledger inputs."""
    if row["stock"] is None:
        raise ValueError("native accumulated food unavailable")
    return GrowthReadback(turn,city_id,row["population"],gross_food_milli,row["stock"],
                          other_food_credit_milli=0 if confirmed_zero_other_credits is True else None,
                          native_surplus_food=row["surplus"],
                          native_overall_growth_percent=row["overall_growth"])


def main():
    import argparse
    import json
    from pathlib import Path
    import socket

    from check_capital import discover, query

    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--turn",type=int,choices=(16,17),required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():
        parser.error("choose a new output file")
    with socket.create_connection(("127.0.0.1",4318),timeout=6) as sock:
        with sock.makefile("rwb") as stream:
            ingame=discover(stream)["InGame"]
            rows=capture(lambda lua:query(stream,ingame,lua),args.turn)
    payload={"schema":"civ6-native-fr2-growth-readback-v1","turn":args.turn,"cities":rows,
             "limitations":["read-only capture; no turn advancement","null is an unavailable getter, not zero",
                            "mod manifest and separate food credits are not read by this probe"]}
    with args.output.open("x",encoding="utf-8") as fp:
        json.dump(payload,fp,default=str,indent=2,allow_nan=False)
        fp.write("\n")


if __name__ == "__main__":
    main()
