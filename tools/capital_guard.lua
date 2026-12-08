local p=Players[0]
local c=p:GetCities():GetCapitalCity()
if not c then return "no_capital" end
local vis=PlayersVisibility[0]
local threats=0
local ranged=0
for dx=-4,4 do for dy=-4,4 do
 local plot=Map.GetPlotXY(c:GetX(),c:GetY(),dx,dy)
 if plot and Map.GetPlotDistance(c:GetX(),c:GetY(),plot:GetX(),plot:GetY())<=4 and vis:IsVisible(plot:GetX(),plot:GetY()) then
  for _,u in ipairs(Units.GetUnitsInPlot(plot) or {}) do
   local def=GameInfo.Units[u:GetType()]
   if u:GetOwner()==0 then
    if def.RangedCombat>0 then ranged=ranged+1 end
   elseif p:GetDiplomacy():IsAtWarWith(u:GetOwner()) and (def.Combat>0 or def.RangedCombat>0) then threats=threats+1 end
  end
 end
end end
if threats==0 or ranged>=math.min(2,threats) then return "observe|"..threats.."|"..ranged end
for _,name in ipairs({"UNIT_ARCHER","UNIT_SLINGER"}) do
 local hash=GameInfo.Units[name].Hash
 if c:GetBuildQueue():GetCurrentProductionTypeHash()==hash then return "guard|"..name end
 local args={[CityOperationTypes.PARAM_UNIT_TYPE]=hash,[CityOperationTypes.PARAM_INSERT_MODE]=CityOperationTypes.VALUE_EXCLUSIVE}
 if CityManager.CanStartOperation(c,CityOperationTypes.BUILD,args,true) then
  CityManager.RequestOperation(c,CityOperationTypes.BUILD,args)
  return "guard|"..name
 end
end
return "no_legal_defender"
