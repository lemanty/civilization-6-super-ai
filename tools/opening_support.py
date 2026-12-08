"""Policy and governor decisions at normal player-control checkpoints."""
import time
from paris_pair_test import ask

CARDS={"UNIT_SLINGER":"POLICY_AGOGE","UNIT_WARRIOR":"POLICY_AGOGE","UNIT_HORSEMAN":"POLICY_MANEUVER",
       "UNIT_ARCHER":"POLICY_AGOGE","UNIT_HEAVY_CHARIOT":"POLICY_MANEUVER",
       "UNIT_SETTLER":"POLICY_COLONIZATION","UNIT_BUILDER":"POLICY_ILKUM"}


def support(unit, governor, record):
    card=CARDS.get(unit)
    if card:
        result=ask("""
local c=Players[0]:GetCulture()
local p=GameInfo.Policies["%s"]
if c:IsPolicyActive(p.Hash) then return "active" end
if c:IsPolicyObsolete(p.Hash) or not c:IsPolicyUnlocked(p.Hash) then return "locked" end
if c:PolicyChangeMade() or not Game.IsAllowStrategicCommands(0) or not(c:CivicCompletedThisTurn() or c:GetNumPolicySlotsOpen()>0) then return "no_free_swap" end
for i=0,c:GetNumPolicySlots()-1 do
    local slot=GameInfo.GovernmentSlots[c:GetSlotType(i)].GovernmentSlotType
    if slot==p.GovernmentSlotType or (slot=="SLOT_WILDCARD" and c:GetSlotPolicy(i)<0) then
        c:RequestPolicyChanges({i},{[i]=p.Hash})
        return "requested"
    end
end
return "no_slot" """ % card)
        if result=="requested":
            time.sleep(.3)
            result=ask('return Players[0]:GetCulture():IsPolicyActive(GameInfo.Policies["'+card+'"].Hash) and "active" or "unconfirmed"')
        record("production_policy",unit=unit,card=card,status=result)
    status=ask("""
local city=Players[0]:GetCities():GetCapitalCity()
local gs=Players[0]:GetGovernors()
local d=GameInfo.Governors["%s"]
local g=gs:GetGovernor(d.Hash)
if not g then
    if not gs:CanAppoint() then return "no_title" end
    UI.RequestPlayerOperation(0,PlayerOperations.APPOINT_GOVERNOR,{[PlayerOperations.PARAM_GOVERNOR_TYPE]=d.Index})
    return "appointment_requested"
end
local c=g:GetAssignedCity()
if c then return tostring(c:GetID()).."|"..tostring(g:IsEstablished()) end
if city:GetAssignedGovernor()~=nil then return "capital_occupied" end
UI.RequestPlayerOperation(0,PlayerOperations.ASSIGN_GOVERNOR,{[PlayerOperations.PARAM_GOVERNOR_TYPE]=d.Index,[PlayerOperations.PARAM_PLAYER_ONE]=0,[PlayerOperations.PARAM_CITY_DEST]=city:GetID()})
return "assignment_requested" """ % governor)
    record("governor",governor=governor,status=status)

def place_development_district(record):
    """Use legal tiles and current ruleset yields, without replacing a queued item."""
    result=ask("""
local c=Players[0]:GetCities():GetCapitalCity()
if c:GetBuildQueue():GetSize()>0 then return "occupied" end
local best=nil
for _,kind in ipairs({"DISTRICT_CAMPUS","DISTRICT_GOVERNMENT"}) do
 local d=GameInfo.Districts[kind]
 local params={[CityOperationTypes.PARAM_DISTRICT_TYPE]=d.Hash}
 local targets=CityManager.GetOperationTargets(c,CityOperationTypes.BUILD,params)
 for _,idx in ipairs(targets and targets[CityOperationResults.PLOTS] or {}) do
    local p=Map.GetPlotByIndex(idx)
    local benefit=0
    if kind=="DISTRICT_CAMPUS" then
        benefit=p:GetAdjacencyYield(0,c:GetID(),d.Index,YieldTypes.SCIENCE)
    else
        for dir=0,5 do
            local adj=Map.GetAdjacentPlot(p:GetX(),p:GetY(),dir)
            if adj and adj:GetOwner()==0 then
                local id=adj:GetDistrictType()
                local row=id>=0 and GameInfo.Districts[id]
                if row and (row.DistrictType=="DISTRICT_CAMPUS" or row.DistrictType=="DISTRICT_HOLY_SITE"
                       or row.DistrictType=="DISTRICT_COMMERCIAL_HUB" or row.DistrictType=="DISTRICT_THEATER"
                       or row.DistrictType=="DISTRICT_HARBOR" or row.DistrictType=="DISTRICT_INDUSTRIAL_ZONE") then
                    benefit=benefit+1
                end
            end
        end
    end
    local culture=p:GetYield(YieldTypes.CULTURE)
    if benefit>0 and (not best or benefit>best.score or
        (benefit==best.score and (culture<best.culture or (culture==best.culture and idx<best.idx)))) then
        best={idx=idx,score=benefit,culture=culture,kind=kind,hash=d.Hash}
    end
 end
end
if not best then return "no_beneficial_legal_site" end
local p=Map.GetPlotByIndex(best.idx)
local params={[CityOperationTypes.PARAM_DISTRICT_TYPE]=best.hash,
 [CityOperationTypes.PARAM_X]=p:GetX(),[CityOperationTypes.PARAM_Y]=p:GetY(),
 [CityOperationTypes.PARAM_INSERT_MODE]=CityOperationTypes.VALUE_EXCLUSIVE}
if not CityManager.CanStartOperation(c,CityOperationTypes.BUILD,params,true) then return "unavailable" end
CityManager.RequestOperation(c,CityOperationTypes.BUILD,params)
return table.concat({best.kind,best.idx,best.score},"|")
""")
    fields=result.split("|")
    if len(fields)==3:
        time.sleep(.35)
        kind=fields[0]
        queue=ask("return tostring(Players[0]:GetCities():GetCapitalCity():GetBuildQueue():GetCurrentProductionTypeHash())")
        expected=ask(f'return tostring(GameInfo.Districts["{kind}"].Hash)')
        record("district_plan",district=kind,plot=int(fields[1]),adjacency_estimate=int(fields[2]),confirmed=queue==expected)
    else:
        record("district_plan",status=result)
