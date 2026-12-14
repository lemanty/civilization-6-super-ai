"""Read-only JP2 Holy Site yield-source probe; no game or save operations."""
from decimal import Decimal

from native_fr2_growth_probe import DECIMAL

PHASES = {"t60": 60, "t61_pre_envoy": 61, "t61_post_envoy": 61}
YIELDS = ("ordinary_faith", "ordinary_production", "adjacency_faith",
          "adjacency_production")
WITNESS_PLOT = 2343

# Getter candidates from Firaxis CitySupport.lua and ReligionScreen.lua.
# The installed runtime can expose fewer getters; record missing values as "-".
LUA = r"""
local function guard()
 local cfg=PlayerConfigurations[0]
 local speed=GameInfo.GameSpeeds[GameConfiguration.GetGameSpeedType()]
 if Game.GetLocalPlayer()~=0 or Game.GetCurrentGameTurn()~=%d
 or AutoplayManager.IsActive() or not cfg or cfg:GetLeaderTypeName()~="LEADER_HOJO"
 or not speed or speed.GameSpeedType~="GAMESPEED_ONLINE"
 or GameConfiguration.GetRuleSet()~="RULESET_EXPANSION_2"
 or tostring(MapConfiguration.GetValue("RANDOM_SEED"))~="562839859"
 or tostring(GameConfiguration.GetValue("GAME_SYNC_RANDOM_SEED"))~="562839858"
 or Map.GetGridSize()~=74 then error("JP2 readback guard") end
end
local function get(f)
 local ok,v=pcall(f)
 if ok then return v end
end
local function num(v)
 if type(v)~="number" or v~=v or math.abs(v)>=1e12 then return "-" end
 return string.format("%%.9f",v)
end
local function flag(v)
 if type(v)~="boolean" then return "-" end
 return v and "1" or "0"
end
local function workEthic(majority)
 if type(majority)~="number" then return nil end
 if majority<=0 then return false end
 local religions=get(function() return Game.GetReligion():GetReligions() end)
 if type(religions)~="table" then return nil end
 for _,r in pairs(religions) do
  if type(r)=="table" and r.Religion==majority and type(r.Beliefs)=="table" then
   local work=false
   for _,id in pairs(r.Beliefs) do
    local b=GameInfo.Beliefs[id]
    if not b then return nil end
    if b.BeliefType=="BELIEF_WORK_ETHIC" then work=true end
   end
   return work
  end
 end
end
local function scripture(p)
 local c=p:GetCulture()
 local n=c:GetNumPolicySlots()
 if type(n)~="number" or n<1 or n>30 then return nil end
 local active=false
 for i=0,n-1 do
  local id=c:GetSlotPolicy(i)
  if type(id)~="number" then return nil end
  if id>=0 then
   local row=GameInfo.Policies[id]
   if not row then return nil end
   if row.PolicyType=="POLICY_SCRIPTURE" then active=true end
  end
 end
 return active
end
guard()
local p=Players[0]
local rows={tostring(Game.GetCurrentGameTurn()).."|"..flag(get(function() return scripture(p) end))}
local holy=GameInfo.Districts["DISTRICT_HOLY_SITE"].Index
local faith=GameInfo.Yields["YIELD_FAITH"].Index
local prod=GameInfo.Yields["YIELD_PRODUCTION"].Index
for _,c in p:GetCities():Members() do
 local ds=c:GetDistricts()
 local majority=get(function() return c:GetReligion():GetMajorityReligion() end)
 for _,d in ds:Members() do
  if d:GetType()==holy then
   local x,y=d:GetX(),d:GetY()
   local plot=Map.GetPlot(x,y)
   local arch=false
   for i=0,5 do
    local near=Map.GetAdjacentPlot(x,y,i)
    if near and near:GetIndex()==2343 then arch=true end
   end
   local religion="-"
   if type(majority)=="number" and math.floor(majority)==majority then religion=tostring(majority) end
   rows[#rows+1]=table.concat({c:GetID(),plot:GetIndex(), religion,
    flag(get(function() return ds:HasDistrict(holy,true) end)),
    flag(get(function() return ds:IsPillaged(holy) end)), flag(workEthic(majority)), flag(arch),
    num(get(function() return d:GetYield(faith) end)),num(get(function() return d:GetYield(prod) end)),
    num(get(function() return d:GetAdjacencyYield(faith) end)),
    num(get(function() return d:GetAdjacencyYield(prod) end))},"|")
  end
 end
end
guard()
return table.concat(rows,";")
"""


def request(phase):
    if phase not in PHASES:
        raise ValueError("expected archived JP2 snapshot label")
    return LUA % PHASES[phase]


def flag(raw):
    if raw not in ("-", "0", "1"):
        raise ValueError("invalid native flag")
    return {"-": None, "0": False, "1": True}[raw]


def parse(text, phase):
    request(phase)
    if not isinstance(text, str) or len(text) > 4096:
        raise ValueError("invalid bounded response")
    header, *rows = text.strip().split(";")
    turn, scripture = header.split("|")
    if turn != str(PHASES[phase]) or len(rows) != 8:
        raise ValueError("unexpected native turn or site roster")
    output = {}
    cities = set()
    for row in rows:
        city, plot, religion, completed, pillaged, work, near, *yields = row.split("|")
        if not all(v.isascii() and v.isdecimal() for v in (city, plot)):
            raise ValueError("invalid JP2 city or plot identity")
        city, plot = int(city), int(plot)
        if not 0 < city < 2**31 or not 0 <= plot < 3404 or city in cities or plot in output:
            raise ValueError("duplicate or invalid JP2 city/plot")
        cities.add(city)
        if religion != "-" and (not religion.lstrip("-").isascii()
                                or not religion.lstrip("-").isdecimal()
                                or len(religion)>5):
            raise ValueError("invalid predominant religion")
        if flag(completed) is not True:
            raise ValueError("expected eight completed Holy Sites")
        rates = {}
        for key, raw in zip(YIELDS, yields, strict=True):
            if raw != "-" and not DECIMAL.fullmatch(raw):
                raise ValueError("invalid native yield")
            rates[key] = None if raw == "-" else Decimal(raw)
        output[plot] = {"city_id":city, "completed":True, "pillaged":flag(pillaged),
                        "majority_religion":None if religion == "-" else int(religion),
                        "work_ethic":flag(work), "adjacent_to_2343":flag(near), **rates}
    if sum(row["adjacent_to_2343"] is True for row in output.values()) != 3:
        raise ValueError("JP2 plot 2343 geometry check failed")
    return {"schema":"civ6-native-jp2-work-ethic-v1", "turn":int(turn), "phase_label":phase,
            "phase_label_proven_by_game":False, "scripture_policy_active":flag(scripture),
            "sites_by_plot":dict(sorted(output.items()))}


def capture(read, phase):
    """Inject the existing authorized, read-only InGame transport; perform no I/O here."""
    lua = request(phase)
    first, second = parse(read(lua), phase), parse(read(lua), phase)
    if first != second:
        raise ValueError("JP2 native readback drifted")
    return first
