"""Check post-capital settlers during player-control checkpoints."""
import time
from paris_pair_test import ask

OBS = """
local out={}
for _,u in Players[0]:GetUnits():Members() do
 if GameInfo.Units[u:GetType()].UnitType=="UNIT_SETTLER" then
  table.insert(out,table.concat({u:GetID(),u:GetX(),u:GetY(),u:GetMovesRemaining()},"|"))
 end
end
return table.concat(out,";")
"""

ACTION = """
local p=Players[0]
local u=p:GetUnits():FindID(uid)
if not u then return "gone|-1" end
if u:GetMovesRemaining()<=0 then return "spent_moves|"..target end
local vis=PlayersVisibility[0]
local function safe(plot)
 if not plot or not vis:IsVisible(plot:GetX(),plot:GetY()) then return false end
 for i=-1,5 do
  local n=i==-1 and plot or Map.GetAdjacentPlot(plot:GetX(),plot:GetY(),i)
  if n and vis:IsVisible(n:GetX(),n:GetY()) then
   for _,other in ipairs(Units.GetUnitsInPlot(n) or {}) do
    if other:GetOwner()~=0 and (other:GetOwner()==63 or p:GetDiplomacy():IsAtWarWith(other:GetOwner())) then return false end
   end
  end
 end
 return true
end
local here=Map.GetPlot(u:GetX(),u:GetY())
if safe(here) and UnitManager.CanStartOperation(u,UnitOperationTypes.FOUND_CITY,nil,nil) then
 UnitManager.RequestOperation(u,UnitOperationTypes.FOUND_CITY)
 return "found_requested|"..here:GetIndex()
end
local ai=p:GetGrandStrategicAI()
if not ai then return "no_recommendation|-1" end
local best,rank=nil,-99999
for _,rec in pairs(ai:GetSettlementRecommendations(10) or {}) do
 local idx=rec.SettlingLocation
 local plot=Map.GetPlotByIndex(idx)
 if idx~=avoid and not reserved[idx] and safe(plot) and plot:GetOwner()==-1 and idx~=here:GetIndex() then
  local path=UnitManager.GetMoveToPathEx(u,idx)
  local steps=path and path.plots or {}
  if #steps>1 and steps[#steps]==idx then
   local clear=true
   for _,step in ipairs(steps) do if not safe(Map.GetPlotByIndex(step)) then clear=false break end end
   local v=(idx==target and 1000 or 0)-#steps
   if clear and v>rank then best=plot rank=v end
  end
 end
end
if not best then return "no_visible_safe_route|-1" end
local args={[UnitOperationTypes.PARAM_X]=best:GetX(),[UnitOperationTypes.PARAM_Y]=best:GetY()}
if not UnitManager.CanStartOperation(u,UnitOperationTypes.MOVE_TO,nil,args) then return "move_blocked|"..best:GetIndex() end
UnitManager.RequestOperation(u,UnitOperationTypes.MOVE_TO,args)
return "move_requested|"..best:GetIndex()
"""

def track(turn,state,log):
    rows=ask(OBS)
    live={}
    for row in filter(None,rows.split(";")):
        uid,x,y,moves=map(int,row.split("|"))
        live[uid]=(x,y,moves)
    for uid in state.keys()-live.keys():
        log("settler_disappeared",turn=turn,unit=uid,last_xy=state[uid]["history"][-1])
        del state[uid]
    for uid,(x,y,moves) in live.items():
        unit=state.setdefault(uid,dict(first=turn,history=[],target=-1))
        history=unit["history"]
        stalled=(x,y) in history[-2:]
        history.append((x,y))
        peers=",".join(f"[{v['target']}]=true" for key,v in state.items() if key!=uid and v["target"]>=0)
        avoid=unit["target"] if stalled and len(history)>=3 and history[-3]==(x,y) else -1
        header=f"local uid,target,avoid={uid},{unit['target']},{avoid} local reserved={{{peers}}} "
        action,target=ask(header+ACTION).split("|")
        unit["target"]=int(target)
        verified=False
        if action=="found_requested":
            time.sleep(.4)
            verified=ask(f"local c=Cities.GetCityInPlot({x},{y}) return tostring(c~=nil and c:GetOwner()==0)")=="true"
        log("settler_tracking",turn=turn,unit=uid,x=x,y=y,moves=moves,observed_turns=turn-unit["first"],
            repeated_position=stalled,action=action,target=int(target),founded=verified)
    return bool(live)
