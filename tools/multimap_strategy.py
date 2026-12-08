"""Production, government and religion choices at ordinary player-control checkpoints."""
from paris_pair_test import ask
from opening_support import support
from faith_opening import SITE,profile
from prophet_race import prophet_race
import time

STATE="""
local p=Players[0]
local culture=p:GetCulture()
local cs=p:GetCities()
local capital=cs:GetCapitalCity()
local gov=GameInfo.Governments[culture:GetCurrentGovernment()]
local settlers=0
for _,u in p:GetUnits():Members() do if GameInfo.Units[u:GetType()].UnitType=="UNIT_SETTLER" then settlers=settlers+1 end end
return table.concat({Game.GetCurrentGameTurn(),cs:GetCount(),settlers,tostring(culture:IsPolicyUnlocked(GameInfo.Policies.POLICY_COLONIZATION.Hash)),
tostring(culture:IsPolicyActive(GameInfo.Policies.POLICY_COLONIZATION.Hash)),gov and gov.GovernmentType or "none"},"|")
"""
BUILD="""
local p=Players[0]
local q=p:GetCities()
local rows={}
local colon=p:GetCulture():IsPolicyActive(GameInfo.Policies.POLICY_COLONIZATION.Hash)
local ready=0
for _,u in p:GetUnits():Members() do if GameInfo.Units[u:GetType()].UnitType=="UNIT_SETTLER" then ready=ready+1 end end
local settlers=GameInfo.Units.UNIT_SETTLER
local producing=0
for _,c in q:Members() do if c:GetBuildQueue():GetCurrentProductionTypeHash()==settlers.Hash then producing=producing+1 end end
for _,c in q:Members() do
 local queue=c:GetBuildQueue()
 local desired=nil
 local function propose(row,param)
   if not row then return false end
   if queue:GetCurrentProductionTypeHash()==row.Hash then return true end
   local args={[param]=row.Hash,[CityOperationTypes.PARAM_INSERT_MODE]=CityOperationTypes.VALUE_EXCLUSIVE}
   if CityManager.CanStartOperation(c,CityOperationTypes.BUILD,args,true) then
     CityManager.RequestOperation(c,CityOperationTypes.BUILD,args)
     return true
   end
   return false
 end
 local cap=c:GetID()==q:GetCapitalCity():GetID()
 local burst=colon and q:GetCount()>=3
 if %s and cap then
    desired="reserve_prophet_race"
 elseif queue:GetCurrentProductionTypeHash()==settlers.Hash then desired="UNIT_SETTLER"
 elseif (q:GetCount()+ready+producing<3 or (burst and q:GetCount()+ready+producing<5 and producing<2))
 and propose(settlers,CityOperationTypes.PARAM_UNIT_TYPE) then
    producing=producing+1 desired="UNIT_SETTLER"
 elseif propose(GameInfo.Buildings.BUILDING_GOV_WIDE,CityOperationTypes.PARAM_BUILDING_TYPE) then desired="BUILDING_GOV_WIDE"
 end
 table.insert(rows,tostring(c:GetID())..":"..tostring(desired or "delegate"))
end
return table.concat(rows,",")
"""
CHOP="""
local p=Players[0]
for _,u in p:GetUnits():Members() do
 if GameInfo.Units[u:GetType()].UnitType=="UNIT_BUILDER" then
   local plot=Map.GetPlot(u:GetX(),u:GetY())
   local c=Cities.GetPlotPurchaseCity(plot)
   if c and c:GetOwner()==0 and plot:GetFeatureType()==GameInfo.Features.FEATURE_FOREST.Index and
     c:GetBuildQueue():GetCurrentProductionTypeHash()==GameInfo.Units.UNIT_SETTLER.Hash then
      local g=c:GetAssignedGovernor()
      if g and g:IsEstablished() and g:GetType()==GameInfo.Governors.GOVERNOR_THE_RESOURCE_MANAGER.Index and
        UnitManager.CanStartOperation(u,UnitOperationTypes.REMOVE_FEATURE,nil,nil) then
         UnitManager.RequestOperation(u,UnitOperationTypes.REMOVE_FEATURE)
         return table.concat({u:GetX(),u:GetY(),c:GetID()},"|")
      end
   end
 end
end
return "unavailable"
"""
def checkpoint(japan,log):
    turn,n,settlers,unlocked,active,gov=ask(STATE).split("|")
    if gov in ("GOVERNMENT_CHIEFDOM","none"):
        result=ask("""
local c=Players[0]:GetCulture()
for _,name in ipairs({"GOVERNMENT_CLASSICAL_REPUBLIC","GOVERNMENT_AUTOCRACY","GOVERNMENT_OLIGARCHY"}) do
 local g=GameInfo.Governments[name]
 if c:CanChangeGovernmentAtAll() and not c:GovernmentChangeMade() and c:IsGovernmentUnlocked(g.Hash) then
    c:RequestChangeGovernment(g.Hash) return name
 end
end return "locked" """)
        if result!="locked":
            time.sleep(.3)
            log("government",requested=result,actual=ask(STATE).split("|")[-1])
    support("UNIT_SETTLER" if unlocked=="true" else None,"GOVERNOR_THE_RESOURCE_MANAGER",log)
    reserve=False
    if japan:
        race=prophet_race(apply=True)
        log("prophet_race",turn=int(turn),**race)
        reserve=race["reserve"]
        holy=ask('local c=Players[0]:GetCities():GetCapitalCity() return tostring(c:GetDistricts():HasDistrict(GameInfo.Districts.DISTRICT_HOLY_SITE.Index))')
        if holy=="false":
            log("holy_site",selection=ask(SITE))
        data=profile()
        log("era",**data)
        from faith_opening import checkpoint as faith_check
        faith_check(log,int(turn),purchase="UNIT_BUILDER")
        result=ask("""
local world=Game.GetReligion()
local player=Players[0]:GetReligion()
local id=player:GetReligionTypeCreated()
local b=GameInfo.Beliefs.BELIEF_WORK_ETHIC
local earned=player:GetNumBeliefsEarned()
local used={}
local equipped=0
for _,religion in ipairs(world:GetReligions()) do
 used[religion.Religion]=true
 if religion.Founder==0 then
  for _,belief in ipairs(religion.Beliefs) do
   if belief==b.Index then return "equipped" end
   equipped=equipped+1
  end
 end
end
if earned<=equipped then return "no_belief_slot" end
if id<0 then
 local r=GameInfo.Religions.RELIGION_SHINTO
 if not r or used[r.Index] then
  r=nil
  for other in GameInfo.Religions() do
   if other.Index>0 and not other.RequiresCustomName and not used[other.Index] then r=other break end
  end
 end
 if not r then return "no_religion_available" end
 UI.RequestPlayerOperation(0,PlayerOperations.FOUND_RELIGION,{[PlayerOperations.PARAM_RELIGION_TYPE]=r.Hash,[PlayerOperations.PARAM_INSERT_MODE]=PlayerOperations.VALUE_EXCLUSIVE})
 id=r.Index
end
if world:IsInSomeReligion(b.Index) or world:IsTooManyForReligion(b.Index,id) then return "unavailable" end
UI.RequestPlayerOperation(0,PlayerOperations.ADD_BELIEF,{[PlayerOperations.PARAM_BELIEF_TYPE]=b.Hash,[PlayerOperations.PARAM_INSERT_MODE]=PlayerOperations.VALUE_EXCLUSIVE})
return "requested" """)
        log("work_ethic",turn=int(turn),status=result)
    if int(n)>=2 and not reserve:
        from opening_support import place_development_district
        place_development_district(log)
    orders=ask(BUILD%("true" if reserve else "false"))
    time.sleep(.25)
    queues=ask('local a={} for _,c in Players[0]:GetCities():Members() do table.insert(a,c:GetID()..":"..tostring(c:GetBuildQueue():CurrentlyBuilding())) end return table.concat(a,",")',"GameCore_Tuner")
    log("production",turn=int(turn),cities=int(n),orders=orders,queues=queues,colonization=ask(STATE).split("|")[4])
    if "UNIT_SETTLER" in queues:
        chop=ask(CHOP)
        if chop!="unavailable":
            x,y,_=chop.split("|")
            time.sleep(.3)
            log("chop",plot=chop,verified=ask(f"return tostring(Map.GetPlot({x},{y}):GetFeatureType()~=GameInfo.Features.FEATURE_FOREST.Index)")=="true")
