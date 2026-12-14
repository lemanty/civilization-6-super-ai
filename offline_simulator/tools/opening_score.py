"""Read an atomic empire snapshot and calculate a reproducible development score."""
import json
import math
from functools import lru_cache
from pathlib import Path

@lru_cache(maxsize=1)
def legacy_rules():
    """Load the archived V1 rubric only when V1 scoring is actually requested."""
    return json.loads(Path(__file__).with_name("opening_weights.json").read_text(encoding="utf-8"))


def __getattr__(name):
    if name == "RULES":
        return legacy_rules()
    raise AttributeError(name)

QUERY = """
local p=Players[0]
local treasury=p:GetTreasury()
local production,pop,capital,land,civics=0,0,0,0,0
for _,c in p:GetCities():Members() do
    production=production+c:GetYield(YieldTypes.PRODUCTION)
    pop=pop+c:GetPopulation()
    if c:GetX()==65 and c:GetY()==37 then capital=1 end
end
for c in GameInfo.Civics() do
    if p:GetCulture():HasCivic(c.Index) then civics=civics+1 end
end
for i=0,Map.GetPlotCount()-1 do
    local plot=Map.GetPlotByIndex(i)
    if plot:GetOwner()==0 and not plot:IsWater() then land=land+1 end
end
return table.concat({Game.GetCurrentGameTurn(),MapConfiguration.GetValue("RANDOM_SEED"),
    tostring(AutoplayManager.IsActive()),production,p:GetTechs():GetScienceYield(),
    p:GetStats():GetNumTechsResearched(),p:GetCulture():GetCultureYield(),civics,
    treasury:GetGoldYield()-treasury:GetTotalMaintenance(),treasury:GetGoldBalance(),
    land,pop,capital},"|")
"""
FIELDS=("production_per_turn","science_per_turn","technologies","culture_per_turn","civics",
        "net_gold_per_turn","treasury","land_tiles","population","capital_held")
V21_EXTRA_FIELDS=("net_food_per_turn","faith_per_turn")


def v21_capture_query(capital_x, capital_y):
    """Use one native snapshot; sum per-city surplus and read faith rate, not stock."""
    if type(capital_x) is not int or type(capital_y) is not int:
        raise ValueError("native capital coordinates must be integers")
    query=QUERY.replace("c:GetX()==65 and c:GetY()==37",
                        f"c:GetX()=={capital_x} and c:GetY()=={capital_y}")
    return (query.replace("local production,pop,capital,land,civics=0,0,0,0,0",
                          "local production,pop,capital,land,civics,food=0,0,0,0,0,0")
                 .replace("    pop=pop+c:GetPopulation()",
                          "    pop=pop+c:GetPopulation()\n    food=food+c:GetGrowth():GetFoodSurplus()")
                 .replace("    land,pop,capital},", "    land,pop,capital,food,p:GetReligion():GetFaithYield()},"))


def v21_inputs(raw):
    """Drop stocks and population rather than counting them again in V2.1."""
    required=set(FIELDS+V21_EXTRA_FIELDS)
    if raw.keys()!=required:
        raise ValueError("V2.1 endpoint needs all native fields")
    out={k:x for k,x in raw.items() if k not in ("treasury","population")}
    for k in ("technologies","civics","land_tiles","capital_held"):
        if not float(out[k]).is_integer():
            raise ValueError("noninteger endpoint counter: "+k)
        out[k]=int(out[k])
    return out


def component_points(raw):
    """Evaluate observed components without inventing values for missing fields."""
    rules=legacy_rules()["metrics"]
    if sum(weight for weight,scale in rules.values())!=100 or not raw or not raw.keys()<=rules.keys():
        raise ValueError("Invalid metric weights or observations")
    points={}
    for name,(weight,scale) in rules.items():
        if name not in raw:
            continue
        x=raw[name]
        if not math.isfinite(x) or scale<=0:
            raise ValueError(name)
        if name=="capital_held":
            fraction=x
        elif name=="net_gold_per_turn":
            fraction=(1+x/(scale+abs(x)))/2
        else:
            fraction=max(0,x)/(scale+max(0,x))
        points[name]=round(weight*fraction,4)
    return points


def score(raw):
    rules=legacy_rules()["metrics"]
    if rules.keys()!=raw.keys():
        raise ValueError("Invalid metric weights or observations")
    points=component_points(raw)
    return dict(version=legacy_rules()["version"],rules=rules,raw=raw,points=points,total=round(sum(points.values()),2))


def measure(endpoint=True):
    from paris_pair_test import read_state
    turn,seed,active,*values=read_state(QUERY).split("|")
    if seed!="-969945420" or (endpoint and (turn!="60" or active!="false")):
        raise ValueError("Outside verified Paris endpoint")
    raw=dict(zip(FIELDS,map(float,values),strict=True))
    return dict(turn=int(turn),**score(raw))


if __name__=="__main__":
    print(json.dumps(measure(endpoint=False)))
