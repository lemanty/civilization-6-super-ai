"""Paris faith-opening pilot. Only submit actions the current rules permit."""
import time
import msvcrt
from paris_pair_test import ask, snapshot, wait_until

PROFILE="""
local p=Players[0]
local e=Game.GetEras()
local cfg=PlayerConfigurations[0]
local active={}
for _,id in ipairs(e:GetPlayerActiveCommemorations(0)) do
    table.insert(active,GameInfo.CommemorationTypes[id].CommemorationType)
end
return table.concat({cfg:GetCivilizationTypeName(),cfg:GetLeaderTypeName(),
  tostring(e:HasGoldenAge(0) or e:HasHeroicGoldenAge(0)),e:GetPlayerCurrentScore(0),
  e:GetPlayerGoldenAgeThreshold(0),p:GetReligion():GetFaithBalance(),
  p:GetReligion():GetFaithYield(),table.concat(active,",")},"|")
"""


def profile():
    return dict(zip(("civilization","leader","golden","era_score","golden_threshold",
                    "faith","faith_per_turn","dedications"),ask(PROFILE).split("|"),strict=True))


def research():
    return ask("""
local target=GameInfo.Technologies["TECH_ASTROLOGY"]
local params={[PlayerOperations.PARAM_TECH_TYPE]=target.Hash,
              [PlayerOperations.PARAM_INSERT_MODE]=PlayerOperations.VALUE_EXCLUSIVE}
UI.RequestPlayerOperation(0,PlayerOperations.RESEARCH,params)
return target.Index
""")


def advance():
    turn=snapshot()["turn"]
    ask('UI.RequestAction(ActionTypes.ACTION_ENDTURN,{REASON="UserForced"}) return true')
    return wait_until(lambda s:s["turn"]>turn,50)


SITE="""
local city=Players[0]:GetCities():GetCapitalCity()
local district=GameInfo.Districts["DISTRICT_HOLY_SITE"]
local params={[CityOperationTypes.PARAM_DISTRICT_TYPE]=district.Hash}
local targets=CityManager.GetOperationTargets(city,CityOperationTypes.BUILD,params)
local best,bestYield,bestCulture=nil,-999,999
for _,idx in ipairs(targets and targets[CityOperationResults.PLOTS] or {}) do
    local plot=Map.GetPlotByIndex(idx)
    local yield=plot:GetAdjacencyYield(0,city:GetID(),district.Index,YieldTypes.FAITH)
    local culture=plot:GetYield(YieldTypes.CULTURE)
    if yield>bestYield or (yield==bestYield and (culture<bestCulture or (culture==bestCulture and idx<best))) then
        best,bestYield,bestCulture=idx,yield,culture
    end
end
if not best then return "no_legal_site" end
local plot=Map.GetPlotByIndex(best)
params[CityOperationTypes.PARAM_X]=plot:GetX()
params[CityOperationTypes.PARAM_Y]=plot:GetY()
params[CityOperationTypes.PARAM_INSERT_MODE]=CityOperationTypes.VALUE_EXCLUSIVE
if not CityManager.CanStartOperation(city,CityOperationTypes.BUILD,params,true) then return "no_legal_site" end
CityManager.RequestOperation(city,CityOperationTypes.BUILD,params)
return tostring(best).."|"..bestYield
"""


def prepare(record):
    state=snapshot()
    while state["turn"]<30 and ask('return tostring(Players[0]:GetTechs():HasTech(GameInfo.Technologies["TECH_ASTROLOGY"].Index))')!="true":
        state=advance()
    result=ask(SITE)
    record("holy_site_selection",turn=state["turn"],selection=result)
    if result=="no_legal_site":
        return state
    idx=int(result.split("|")[0])
    while state["turn"]<45:
        completed=ask(f"local p=Map.GetPlotByIndex({idx}) local d=CityManager.GetDistrictAt(p) return tostring(d~=nil and d:GetType()==GameInfo.Districts.DISTRICT_HOLY_SITE.Index and d:IsComplete())")
        if completed=="true":
            record("holy_site_completed",turn=state["turn"],plot=idx)
            return state
        state=advance()
    record("holy_site_unconfirmed",turn=state["turn"])
    return state


def checkpoint(record,turn,purchase="UNIT_SETTLER"):
    if purchase not in ("UNIT_SETTLER","UNIT_BUILDER"): raise ValueError(purchase)
    data=profile()
    record("faith_observation",turn=turn,**data)
    if data["golden"]!="true":
        return
    if "COMMEMORATION_INFRASTRUCTURE" not in data["dedications"].split(","):
        ask("""
local e=Game.GetEras()
for _,id in ipairs(e:GetPlayerCommemorateChoices(0)) do
    local c=GameInfo.CommemorationTypes[id]
    if c and c.CommemorationType=="COMMEMORATION_INFRASTRUCTURE" and #e:GetPlayerActiveCommemorations(0)==0 then
        UI.RequestPlayerOperation(0,PlayerOperations.COMMEMORATE,{[PlayerOperations.PARAM_COMMEMORATION_TYPE]=id})
        break
    end
end
return true""")
        time.sleep(.3)
        if "COMMEMORATION_INFRASTRUCTURE" not in profile()["dedications"].split(","):
            return
    before=snapshot()["units"].count(purchase)
    requested=ask("""
local params={[CityCommandTypes.PARAM_UNIT_TYPE]=GameInfo.Units.UNIT_SETTLER.Hash,
 [CityCommandTypes.PARAM_MILITARY_FORMATION_TYPE]=MilitaryFormationTypes.STANDARD_MILITARY_FORMATION,
 [CityCommandTypes.PARAM_YIELD_TYPE]=YieldTypes.FAITH}
for _,city in Players[0]:GetCities():Members() do
 if CityManager.CanStartCommand(city,CityCommandTypes.PURCHASE,params,false) then
    CityManager.RequestCommand(city,CityCommandTypes.PURCHASE,params)
    return "requested"
 end
end
return "unavailable" """.replace("GameInfo.Units.UNIT_SETTLER","GameInfo.Units."+purchase))
    if requested=="requested":
        time.sleep(.5)
        after=profile()
        record("faith_purchase",unit=purchase,turn=turn,verified=snapshot()["units"].count(purchase)>before and float(after["faith"])<float(data["faith"]),faith_before=data["faith"],faith_after=after["faith"])


if __name__=="__main__":
    from paris_queue import OUT,LOG,events,play,record
    with (OUT/"queue.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        if not any(e.get("faith_route") and e["stage"]=="opening_endpoint" for e in events(LOG)):
            record("loading",action="UNIT_SLINGER",posture="proactive_t12",purpose="holy_site_monumentality")
            play("UNIT_SLINGER","proactive_t12",faith_route=True)
