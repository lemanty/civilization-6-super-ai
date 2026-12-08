"""Read the Prophet race and use legal game actions for Hojo's religion opening."""
from paris_pair_test import ask

LUA = """
local p=Players[0]
local k=GameInfo.GreatPersonClasses.GREAT_PERSON_CLASS_PROPHET.Index
local points=p:GetGreatPeoplePoints()
local gp=Game.GetGreatPeople()
local rel=p:GetReligion()
local id=rel:GetReligionTypeCreated()
local individual,cost=-1,-1
for _,e in ipairs(gp:GetTimeline()) do
 if e.Class==k and e.Individual~=nil then individual=e.Individual cost=e.Cost or -1 break end
end
local prophet=nil
for _,u in p:GetUnits():Members() do
 if GameInfo.Units[u:GetType()].UnitType=="UNIT_GREAT_PROPHET" then prophet=u break end
end
local action="observe"
local reserve=false
local function act()
 if id>=0 then return "founded" end
 if rel:GetNumBeliefsEarned()>0 then return "choose_religion" end
 if prophet then
  if UnitManager.CanStartOperation(prophet,UnitOperationTypes.FOUND_RELIGION,nil,nil) then
   if apply then UnitManager.RequestOperation(prophet,UnitOperationTypes.FOUND_RELIGION) end
   return "activate"
  end
  local best,dist=nil,9999
  for _,c in p:GetCities():Members() do
   for _,d in c:GetDistricts():Members() do
    if d:GetType()==GameInfo.Districts.DISTRICT_HOLY_SITE.Index and d:IsComplete() then
     local args={[UnitOperationTypes.PARAM_X]=d:GetX(),[UnitOperationTypes.PARAM_Y]=d:GetY()}
     local n=Map.GetPlotDistance(prophet:GetX(),prophet:GetY(),d:GetX(),d:GetY())
     if n<dist and UnitManager.CanStartOperation(prophet,UnitOperationTypes.MOVE_TO,nil,args) then best=args dist=n end
    end
   end
  end
  if best and dist>0 then
   if apply then UnitManager.RequestOperation(prophet,UnitOperationTypes.MOVE_TO,best) end
   return "move_to_holy_site"
  end
  return "await_activation"
 end
 if individual<0 then return "no_candidate" end
 if gp:CanRecruitPerson(0,individual) then
  if apply then UI.RequestPlayerOperation(0,PlayerOperations.RECRUIT_GREAT_PERSON,{[PlayerOperations.PARAM_GREAT_PERSON_INDIVIDUAL_TYPE]=individual}) end
  return "recruit"
 end
 local c=p:GetCities():GetCapitalCity()
 if not c then return "no_capital" end
 reserve=true
 local row=GameInfo.Projects.PROJECT_ENHANCE_DISTRICT_HOLY_SITE
 local args={[CityOperationTypes.PARAM_PROJECT_TYPE]=row.Hash,[CityOperationTypes.PARAM_INSERT_MODE]=CityOperationTypes.VALUE_EXCLUSIVE}
 if c:GetBuildQueue():GetCurrentProductionTypeHash()==row.Hash then return "prayers_in_queue" end
 if CityManager.CanStartOperation(c,CityOperationTypes.BUILD,args,true) then
  if apply then CityManager.RequestOperation(c,CityOperationTypes.BUILD,args) end
  return "start_prayers"
 end
 return "await_holy_site"
end
action=act()
return table.concat({id,points:GetPointsTotal(k),points:GetPointsPerTurn(k),individual,cost,prophet and prophet:GetID() or -1,action,tostring(reserve)},"|")
"""

def prophet_race(apply=False):
    fields=ask("local apply="+("true" if apply else "false")+" "+LUA).split("|")
    numbers=map(float,fields[:6])
    return dict(zip(("religion_id","points","points_per_turn","candidate","cost","unit_id"),numbers,strict=True),
                action=fields[6],reserve=fields[7]=="true")
