"""Record actual Paris citizen assignments and test a food-first opening."""
import time
from paris_pair_test import read_state, ask

TILES="""
local c=Players[0]:GetCities():GetCapitalCity()
local g=c:GetGrowth()
local s={table.concat({Game.GetCurrentGameTurn(),c:GetPopulation(),g:GetTurnsUntilGrowth(),c:GetYield(YieldTypes.FOOD),c:GetYield(YieldTypes.PRODUCTION)},"|")}
local r=CityManager.GetCommandTargets(c,CityCommandTypes.MANAGE,{[CityCommandTypes.PARAM_MANAGE_CITIZEN]=1})
for i,id in ipairs(r[CityCommandResults.PLOTS] or {}) do
 local p=Map.GetPlotByIndex(id)
 if p:GetX()~=c:GetX() or p:GetY()~=c:GetY() then
  table.insert(s,table.concat({id,p:GetX(),p:GetY(),p:GetYield(YieldTypes.FOOD),p:GetYield(YieldTypes.PRODUCTION),r[CityCommandResults.CITIZENS][i],r[CityCommandResults.MAX_CITIZENS][i],r[CityCommandResults.LOCKED_CITIZENS][i]},"|"))
 end
end
if #s==1 then
 for _,id in pairs(Map.GetCityPlots():GetPurchasedPlots(c) or {}) do
    local p=Map.GetPlotByIndex(id)
    if (p:GetX()~=c:GetX() or p:GetY()~=c:GetY()) and Map.GetPlotDistance(c:GetX(),c:GetY(),p:GetX(),p:GetY())<=3 then
        table.insert(s,table.concat({id,p:GetX(),p:GetY(),p:GetYield(YieldTypes.FOOD),p:GetYield(YieldTypes.PRODUCTION),p:GetWorkerCount(),-1,-1},"|"))
    end
 end
end
return table.concat(s,";")
"""


def inspect():
    head,*rows=read_state(TILES).split(";")
    turn,pop,growth,food,prod=map(float,head.split("|"))
    tiles=[dict(zip(("id","x","y","food","production","workers","capacity","locked"),
                    map(int,row.split("|")),strict=True)) for row in rows]
    return dict(turn=int(turn),population=int(pop),growth_turns=growth,food_yield=food,
                production_yield=prod,tiles=tiles)


def focus_tile(record, policy):
    state=inspect()
    record("citizen_snapshot",**state)
    candidates=[p for p in state["tiles"] if p["capacity"]>0 and not p["locked"]]
    if state["population"]!=1 or not candidates:
        return None
    primary,secondary=("food","production") if policy=="food_first" else ("production","food")
    best=max(candidates,key=lambda p:(p[primary],p[secondary],p["workers"],-p["id"]))
    if any(p["locked"] for p in state["tiles"]):
        return None
    toggle(best)
    after=inspect()
    target=next(p for p in after["tiles"] if p["id"]==best["id"])
    record("food_tile_checked",**after)
    if target["locked"] and target["workers"]:
        return target
    return None


def toggle(tile):
    ask("local c=Players[0]:GetCities():GetCapitalCity() CityManager.RequestCommand(c,CityCommandTypes.MANAGE,{[CityCommandTypes.PARAM_MANAGE_CITIZEN]=1,[CityCommandTypes.PARAM_X]=%d,[CityCommandTypes.PARAM_Y]=%d}) return true"%(tile["x"],tile["y"]))
    time.sleep(.4)


if __name__=="__main__":
    import json
    print(json.dumps(inspect()))
