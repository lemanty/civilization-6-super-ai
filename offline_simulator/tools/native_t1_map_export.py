"""Read an already loaded original Civ VI T1; never load, save or advance.

Map truth includes unrevealed plots; policy inputs must apply the fog masks.
Parent/archive and catalog hashes identify supplied files, not the in-game mod set.
"""
import argparse
import hashlib
import json
from pathlib import Path
import socket

from check_capital import discover, query
from headless_six_map_screen import OLD_MAPS, ARCHIVE


READ = """
local p=Players[0]
local cfg=PlayerConfigurations[0]
local vis=PlayersVisibility[0]
if Game.GetCurrentGameTurn()~=1 or Game.GetLocalPlayer()~=0 or AutoplayManager.IsActive()
 or tostring(MapConfiguration.GetValue("RANDOM_SEED"))~="@MS@"
 or tostring(GameConfiguration.GetValue("GAME_SYNC_RANDOM_SEED"))~="@GS@"
 or GameConfiguration.GetRuleSet()~="RULESET_EXPANSION_2"
 or GameInfo.GameSpeeds[GameConfiguration.GetGameSpeedType()].GameSpeedType~="GAMESPEED_ONLINE"
 or cfg:GetLeaderTypeName()~="@LEADER@" then error("wrong original T1 identity") end
local w,h=Map.GetGridSize()
local out={}
local function row(...) local a={...}; for i,v in ipairs(a) do a[i]=tostring(v) end; out[#out+1]=table.concat(a,"|") end
local function named(rows,i,k) local r=rows[i]; return r and r[k] or "-" end
row("H",w,h,Map.GetPlotCount(),cfg:GetCivilizationTypeName())
for i=0,Map.GetPlotCount()-1 do
 local t=Map.GetPlotByIndex(i)
 local x,y=t:GetX(),t:GetY()
 row("T",i,x,y,named(GameInfo.Terrains,t:GetTerrainType(),"TerrainType"),
  named(GameInfo.Features,t:GetFeatureType(),"FeatureType"),named(GameInfo.Resources,t:GetResourceType(),"ResourceType"),
  t:GetOwner(),vis:IsRevealed(x,y),vis:IsVisible(x,y),t:IsWater(),t:IsImpassable(),t:IsRiver(),
  t:GetYield(YieldTypes.FOOD),t:GetYield(YieldTypes.PRODUCTION),t:GetYield(YieldTypes.GOLD),
  t:GetYield(YieldTypes.SCIENCE),t:GetYield(YieldTypes.CULTURE),t:GetYield(YieldTypes.FAITH))
end
for _,u in p:GetUnits():Members() do
 row("U",u:GetID(),u:GetX(),u:GetY(),GameInfo.Units[u:GetType()].UnitType,u:GetMovesRemaining())
end
for _,c in p:GetCities():Members() do
 row("C",c:GetID(),c:GetX(),c:GetY(),c:GetPopulation(),c==p:GetCities():GetCapitalCity())
end
return table.concat(out,";")
"""

LEADERS = {"FR": "LEADER_ELEANOR_FRANCE", "JP": "LEADER_HOJO"}
YIELDS = ("food", "production", "gold", "science", "culture", "faith")
PLOT_LOOP = "for i=0,Map.GetPlotCount()-1 do"


def read_chunks(read, lua, *, chunk_size=24):
    """Bound native print payloads and refuse a mixed-state opening capture."""
    if type(chunk_size) is not int or not 1 <= chunk_size <= 64 or lua.count(PLOT_LOOP) != 1:
        raise ValueError("unsafe plot read budget")

    def batch(first, last):
        query = lua.replace(PLOT_LOOP, f"for i={first},math.min({last},Map.GetPlotCount()-1) do")
        rows = read(query).strip().split(";")
        header = rows[0].split("|")
        if len(header) != 5 or header[0] != "H":
            raise ValueError("invalid native batch header")
        n = int(header[3])
        if not 1 <= n <= 10000:
            raise ValueError("unsupported plot count")
        segment = []
        units = []
        for row in rows[1:]:
            tag, *fields = row.split("|")
            if tag == "T":
                if len(fields) != 18:
                    raise ValueError("truncated native plot row")
                segment.append(row)
            elif tag == "U" and len(fields) == 5:
                units.append(row)
            else:
                raise ValueError("batch is not a complete unsettled T1")
        actual = [int(row.split("|", 2)[1]) for row in segment]
        if actual != list(range(first, min(n, last + 1))) or not units:
            raise ValueError("missing plots or session units in native batch")
        return rows[0], n, sorted(units), segment

    header, n, entities, plots = batch(0, chunk_size - 1)
    for first in range(chunk_size, n, chunk_size):
        h, count, units, segment = batch(first, first + chunk_size - 1)
        if (h, count, units) != (header, n, entities):
            raise ValueError("native opening changed during capture")
        plots.extend(segment)
    # Re-read opening units after the final viewport-independent batch.
    if batch(0, -1) != (header, n, entities, []):
        raise ValueError("native opening changed at capture end")
    return ";".join((header, *plots, *entities))


def flag(x):
    if x not in ("true", "false"):
        raise ValueError("invalid native boolean")
    return x == "true"


def parse(raw):
    rows = [r.split("|") for r in raw.strip().split(";")]
    tag,w,h,n,civ = rows[0]
    w,h,n = map(int,(w,h,n))
    if tag!="H" or w<1 or h<1 or n!=w*h or not civ.startswith("CIVILIZATION_"):
        raise ValueError("invalid native grid")
    tiles,units,cities=[],[],[]
    coords=set()
    for tag,*f in rows[1:]:
        if tag=="T":
            idx,x,y,terrain,feature,resource,owner,revealed,visible,water,blocked,river,*rates=f
            idx,x,y,owner=map(int,(idx,x,y,owner))
            if idx!=len(tiles) or not 0<=x<w or not 0<=y<h or (x,y) in coords or terrain=="-":
                raise ValueError("missing, duplicate or invalid plot")
            coords.add((x,y))
            a,b=flag(revealed),flag(visible)
            if b and not a:
                raise ValueError("visible tile is not marked revealed")
            tiles.append(dict(id=idx,xy=[x,y],terrain=terrain,feature=feature,resource=resource,owner=owner,
                 revealed=a,visible=b,water=flag(water),impassable=flag(blocked),river=flag(river),
                 yields=dict(zip(YIELDS,map(int,rates),strict=True))))
        elif tag in ("U","C"):
            ident,x,y=map(int,f[:3])
            if not 0<=x<w or not 0<=y<h:
                raise ValueError("unit or city outside the grid")
            if tag=="U":
                units.append(dict(id=ident,xy=[x,y],type=f[3],moves_remaining=int(f[4])))
            else:
                cities.append(dict(id=ident,xy=[x,y],population=int(f[3]),capital=flag(f[4])))
        else:
            raise ValueError("unexpected native map row")
    if len(tiles)!=n or any(len(z)!=len({v["id"] for v in z}) for z in (units,cities)):
        raise ValueError("incomplete native map or duplicate entities")
    if not units and not cities:
        raise ValueError("missing player state")
    return dict(civilization=civ,map=dict(width=w,height=h,tiles=tiles),units=units,cities=cities)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def collect(slot,parent,catalog):
    row,=[r for r in json.loads((ARCHIVE/"maps.json").read_text("utf-8")) if r["slot"]==slot]
    parent_hash=sha(parent.read_bytes())
    if parent_hash!=row["sha"].lower():
        raise ValueError("parent save does not match original pinned bytes")
    rule_data=catalog.read_bytes()
    rule_provenance=json.loads(rule_data)["provenance"]
    ms,gs=OLD_MAPS[slot].split("/")
    leader=LEADERS[slot[5:7]]
    lua=READ.replace("@MS@",ms).replace("@GS@",gs).replace("@LEADER@",leader)
    with socket.create_connection(("127.0.0.1",4318),timeout=6) as sock:
        with sock.makefile("rwb") as stream:
            state=discover(stream)["InGame"]
            raw=read_chunks(lambda code: query(stream,state,code), lua)
    result=parse(raw)
    result.update(schema="civ6-native-t1-map-v1",
       identity=dict(slot=slot,turn=1,player=0,map_id=OLD_MAPS[slot],leader=leader,
                     ruleset="RULESET_EXPANSION_2",game_speed="GAMESPEED_ONLINE"),
       provenance=dict(parent_sha256=parent_hash,rules_catalog_sha256=sha(rule_data),
                       rules_catalog=rule_provenance,capture_sha256=sha(raw.strip().encode()),
                       save_loaded_identity_verified_by="live seed pair, profile and leader; not file path",
                       live_mod_manifest_verified=False),
       limitations=["plot yields are engine reports; unrevealed values are not policy inputs",
                    "road, individual river edges, nonlocal starting entities and progression are not captured"])
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--slot",choices=OLD_MAPS,required=True)
    ap.add_argument("--parent-save",type=Path,required=True)
    ap.add_argument("--rules-catalog",type=Path,required=True)
    ap.add_argument("--output",type=Path)
    args=ap.parse_args()
    artifact=json.dumps(collect(args.slot,args.parent_save,args.rules_catalog),indent=2,allow_nan=False)
    if args.output:
        with args.output.open("x",encoding="utf-8") as f:
            f.write(artifact+"\n")
    else:
        print(artifact)
