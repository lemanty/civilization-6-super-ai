"""Select from the settler's current hex and visible, reachable neighboring land."""
from paris_pair_test import ask
import time

SETTLER="""
local u=nil
for _,unit in Players[0]:GetUnits():Members() do
 if GameInfo.Units[unit:GetType()].UnitType=="UNIT_SETTLER" then u=unit break end
end
if not u then error("settler missing") end
"""
CANDIDATES=SETTLER+"""
local x,y=u:GetX(),u:GetY()
local vis=PlayersVisibility[0]
local rows={}
for dir=-1,5 do
 local p
 if dir==-1 then p=Map.GetPlot(x,y) else p=Map.GetAdjacentPlot(x,y,dir) end
 if p and vis:IsVisible(p:GetX(),p:GetY()) and not p:IsWater() and not p:IsMountain() and p:GetOwner()==-1 then
    local move={[UnitOperationTypes.PARAM_X]=p:GetX(),[UnitOperationTypes.PARAM_Y]=p:GetY()}
    if dir==-1 or UnitManager.CanStartOperation(u,UnitOperationTypes.MOVE_TO,nil,move) then
      local best=0
      for j=0,5 do
        local n=Map.GetAdjacentPlot(p:GetX(),p:GetY(),j)
        if n and vis:IsVisible(n:GetX(),n:GetY()) then
          best=math.max(best,2*n:GetYield(YieldTypes.FOOD)+n:GetYield(YieldTypes.PRODUCTION))
        end
      end
      table.insert(rows,table.concat({dir,p:GetX(),p:GetY(),math.max(2,p:GetYield(YieldTypes.FOOD)),math.max(1,p:GetYield(YieldTypes.PRODUCTION)),best,p:IsFreshWater() and 1 or 0},"|"))
    end
 end
end
return table.concat(rows,";")
"""
def settle(mode, log, model=None):
    rows=[list(map(int,r.split("|"))) for r in ask(CANDIDATES).split(";") if r]
    home=next(r for r in rows if r[0]==-1)
    def value(r):
        return 2*r[3]+2*r[4]+r[5]+4*r[6]-3*(r[0]!=-1)
    target=max(rows,key=value) if mode!="in_place" else home
    if mode=="explore" and len(rows)>1: target=max((r for r in rows if r[0]!=-1),key=value)
    if model and mode=="learned":
        target=max(rows,key=lambda r:model(r))
    log("site_decision",candidates=rows,chosen=target,mode=mode)
    if target!=home:
        x,y=target[1:3]
        ask(SETTLER+f"UnitManager.RequestOperation(u,UnitOperationTypes.MOVE_TO,{{[UnitOperationTypes.PARAM_X]={x},[UnitOperationTypes.PARAM_Y]={y}}}) return true")
        time.sleep(.8)
    for _ in range(3):
        result=ask(SETTLER+"""
if UnitManager.CanStartOperation(u,UnitOperationTypes.FOUND_CITY,nil,nil) then
 UnitManager.RequestOperation(u,UnitOperationTypes.FOUND_CITY)
 return "requested"
end
return "wait" """)
        time.sleep(.6)
        cap=ask('local c=Players[0]:GetCities():GetCapitalCity() if c then return table.concat({c:GetX(),c:GetY(),Game.GetCurrentGameTurn()},"|") end return "none"')
        if cap!="none":
            x,y,t=map(int,cap.split("|"))
            actual=next((r for r in rows if r[1:3]==[x,y]),None)
            if actual is None: raise ValueError("Unexpected founding site")
            log("founded",x=x,y=y,turn=t,delay=t-1,features=actual)
            return x,y,actual
        if result=="requested": raise RuntimeError("Founding not confirmed")
        advance()
    raise RuntimeError("Unable to found within two turns")


def advance():
    start=int(ask("return Game.GetCurrentGameTurn()"))
    ask('UI.RequestAction(ActionTypes.ACTION_ENDTURN,{REASON="UserForced"}) return true')
    for _ in range(70):
        time.sleep(.45)
        if int(ask("return Game.GetCurrentGameTurn()"))>start:return
    raise TimeoutError("Turn did not advance")
