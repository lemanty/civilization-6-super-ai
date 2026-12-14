"""Narrow GS Holy Site placement / base adjacency from installed rules.

Only public, complete neighborhoods and feature/resource-free placement
centers are modeled. Cost scaling, unverified beliefs and policies,
adjacent district completion timing, and map seams are not inferred.
"""
from dataclasses import dataclass
from pathlib import Path
import sqlite3

from headless_native_effects import _one, _rows
from headless_settlement import distance
from headless_unit_env import adjacent

HOLY_SITE = "DISTRICT_HOLY_SITE"


@dataclass(frozen=True)
class Rules:
    land: frozenset
    terrains: frozenset
    wonders: frozenset
    features: frozenset
    districts: frozenset
    ley_lines: frozenset
    resources: frozenset
    adjacency: tuple
    japan: int
    population_step: int
    base_cost: int


def read_holy_site_rules(db):
    """Reject an unexpected installed catalog rather than reinterpret it."""
    uri = Path(db).resolve().as_uri() + "?mode=ro&immutable=1"
    with sqlite3.connect(uri, uri=True) as c:
        tech, cost, required, pop, unique = c.execute(
            "select PrereqTech,Cost,RequiresPlacement,RequiresPopulation,OnePerCity "
            "from Districts where DistrictType=?", (HOLY_SITE,)).fetchone()
        if (tech,required,pop,unique)!=("TECH_ASTROLOGY",1,1,1):
            raise ValueError("unrecognized Holy Site rule")
        if c.execute("select 1 from District_ValidTerrains where DistrictType=?", (HOLY_SITE,)).fetchone():
            raise ValueError("unrecognized Holy Site terrain whitelist")
        step, = c.execute("select Value from GlobalParameters where Name='DISTRICT_POPULATION_REQUIRED_PER'").fetchone()
        land = frozenset(x[0] for x in c.execute("select TerrainType from Terrains where not Water and not Impassable"))
        terrains = frozenset(x[0] for x in c.execute("select TerrainType from Terrains"))
        wonders = frozenset(x[0] for x in c.execute("select FeatureType from Features where NaturalWonder"))
        features = frozenset(x[0] for x in c.execute("select FeatureType from Features"))
        districts = frozenset(x[0] for x in c.execute("select DistrictType from Districts"))
        ley_lines = frozenset(x[0] for x in c.execute("select ResourceType from Resources where ResourceClassType='RESOURCECLASS_LEY_LINE'"))
        resources = frozenset(x[0] for x in c.execute("select ResourceType from Resources"))
        c.row_factory = sqlite3.Row
        records = c.execute("select a.* from Adjacency_YieldChanges a join District_Adjacencies d "
                            "on d.YieldChangeId=a.ID where d.DistrictType=? order by a.ID", (HOLY_SITE,)).fetchall()
        excluded = ("AdjacentSeaResource","AdjacentRiver","AdjacentWonder","AdjacentImprovement",
                    "PrereqCivic","PrereqTech","ObsoleteCivic","ObsoleteTech","AdjacentResource","Self")
        rows = []
        for row in records:
            if row["YieldType"]!="YIELD_FAITH" or any(row[k] for k in excluded):
                raise ValueError("unsupported Holy Site adjacency effect")
            criteria = [("terrain",row["AdjacentTerrain"]),("feature",row["AdjacentFeature"]),
                        ("district",row["AdjacentDistrict"]),("other_district",row["OtherDistrictAdjacent"]),
                        ("wonder",row["AdjacentNaturalWonder"]),("ley_line",row["AdjacentResourceClass"]=="RESOURCECLASS_LEY_LINE")]
            chosen = [(k,v) for k,v in criteria if v]
            if (len(chosen)!=1 or row["AdjacentResourceClass"] not in ("NO_RESOURCECLASS","RESOURCECLASS_LEY_LINE")
                    or row["TilesRequired"]<1 or row["YieldChange"]<1):
                raise ValueError("ambiguous Holy Site adjacency effect")
            rows.append((*chosen[0],row["TilesRequired"],row["YieldChange"]))
        mod = "TRAIT_ADJACENT_DISTRICTS_HOLYSITE_ADJACENCYFAITH"
        args = dict(c.execute("select Name,Value from ModifierArguments where ModifierId=?", (mod,)))
        identity = c.execute("select 1 from CivilizationTraits t join TraitModifiers m using(TraitType) "
                             "join Modifiers e using(ModifierId) where t.CivilizationType='CIVILIZATION_JAPAN' "
                             "and ModifierId=? and ModifierType='MODIFIER_PLAYER_CITIES_DISTRICT_ADJACENCY'", (mod,)).fetchone()
        if not identity or args.get("DistrictType")!=HOLY_SITE or args.get("YieldType")!="YIELD_FAITH":
            raise ValueError("unsupported Japan district modifier")
    if not rows or int(step)<1 or cost<1 or int(args["Amount"])<1:
        raise ValueError("incomplete Holy Site rules")
    return Rules(land,terrains,wonders,features,districts,ley_lines,resources,tuple(rows),int(args["Amount"]),int(step),cost)


def desert_folklore_rows(catalog):
    """Extract only the two known GS rows; do not infer city belief state."""
    tables = catalog["tables"]
    belief = "BELIEF_DESERT_FOLKLORE"
    if _one(tables, "Beliefs", BeliefType=belief)["BeliefClassType"] != "BELIEF_CLASS_PANTHEON":
        raise ValueError("unexpected Desert Folklore belief class")
    ids = {"DESERT_FOLKLORE_FAITHDESERTADJACENCY": "TERRAIN_DESERT",
           "DESERT_FOLKLORE_FAITHDESERTHILLSADJACENCY": "TERRAIN_DESERT_HILLS"}
    links = _rows(tables, "BeliefModifiers", BeliefType=belief)
    if len(links) != 2 or {r["ModifierID"] for r in links} != ids.keys():
        raise ValueError("unexpected Desert Folklore links")
    rule = "MODIFIER_ALL_CITIES_TERRAIN_ADJACENCY"
    requirement = "CITY_FOLLOWS_PANTHEON_REQUIREMENTS"
    dyn = _one(tables, "DynamicModifiers", ModifierType=rule)
    if (dyn["CollectionType"],dyn["EffectType"]) != ("COLLECTION_ALL_CITIES","EFFECT_TERRAIN_ADJACENCY"):
        raise ValueError("unexpected Desert Folklore effect")
    required = _rows(tables, "RequirementSetRequirements", RequirementSetId=requirement)
    if [r["RequirementId"] for r in required] != ["REQUIRES_CITY_FOLLOWS_PANTHEON"]:
        raise ValueError("unexpected Desert Folklore city rule")
    for mod_id, terrain in ids.items():
        mod = _one(tables, "Modifiers", ModifierId=mod_id)
        args = _rows(tables,"ModifierArguments",ModifierId=mod_id)
        vals = {r["Name"]:r["Value"] for r in args}
        if (mod["ModifierType"] != rule or mod["SubjectRequirementSetId"] != requirement
                or any(mod[k] is not None for k in ("OwnerRequirementSetId","OwnerStackLimit","SubjectStackLimit"))
                or any(mod[k] != 0 for k in ("NewOnly","Permanent","Repeatable","RunOnce"))
                or len(args) != len(vals)
                or any((r["Type"],r["Extra"],r["SecondExtra"]) !=
                       ("ARGTYPE_IDENTITY", None, None) for r in args)
                or {k:v for k,v in vals.items() if k != "Description"} !=
                    {"Amount":"1", "DistrictType":HOLY_SITE, "TerrainType":terrain, "YieldType":"YIELD_FAITH"}):
            raise ValueError("unexpected Desert Folklore terrain rule")
    return tuple(("terrain", terrain, 1, 1) for terrain in ids.values())


def _clean(value):
    return None if value in (None,"-") else value


def holy_site_adjacency(rules, neighbors, *, japanese=False, desert_folklore=()):
    """Compute faith from the installed base rows and optional witnessed belief."""
    rows = tuple(neighbors)
    if len(rows)!=6:
        raise ValueError("require a complete six-neighbor survey")
    normalized=[]
    for tile in rows:
        if tile.get("visible") is not True or not {"terrain","feature","resource"}<=tile.keys():
            raise ValueError("require visible terrain, feature, and resource facts")
        t,f,r,d = (_clean(tile.get(k)) for k in ("terrain","feature","resource","district"))
        if (t not in rules.terrains or f is not None and f not in rules.features
                or r is not None and r not in rules.resources or d is not None and d not in rules.districts):
            raise ValueError("unknown Holy Site adjacency fact")
        normalized.append(dict(terrain=t,feature=f,resource=r,district=d,other_district=bool(d),
                               wonder=f in rules.wonders,ley_line=r in rules.ley_lines))
    amount=0
    for field,match,required,rate in (*rules.adjacency,*desert_folklore):
        seen=sum(n[field]==match for n in normalized)
        if field=="other_district" and japanese:
            amount+=seen*rules.japan  # replaces the minor generic district row
        else:
            amount+=seen//required*rate
    return amount


def holy_site_options(rules, *, city_id, center, population, specialty_used, techs, tiles,
                      layout="odd-r", japanese=False, already_placed=False, desert_folklore=()):
    """Supported legal actions, never a native completeness claim.

    City-specific ownership, occupied improvements, and whether this city
    already placed a Holy Site are caller facts. Other cities' district tiles
    may contribute adjacency, but cannot be selected as placement centers.
    """
    if type(population) is not int or population<1 or type(specialty_used) is not int or specialty_used<0:
        raise ValueError("invalid population or specialty slot count")
    if ("TECH_ASTROLOGY" not in techs or already_placed
            or specialty_used>=1+(population-1)//rules.population_step):
        return {}
    if any(t.get("city_id")==city_id and _clean(t.get("district"))==HOLY_SITE for t in tiles.values()):
        return {}
    result={}
    for xy,t in tiles.items():
        if (t.get("city_id")!=city_id or t.get("visible") is not True or xy==center
                or not 1<=distance(center,xy,layout)<=3 or t.get("terrain") not in rules.land
                or not {"feature","resource"}<=t.keys()
                or any(_clean(t.get(k)) is not None for k in ("feature","resource","district","improvement"))
                or t.get("occupied",False) or t.get("blocked",False)):
            continue
        neighbors = [tiles.get(adjacent(xy,layout,i)) for i in range(6)]
        if any(n is None or n.get("visible") is not True or not {"terrain","feature","resource"}<=n.keys()
               for n in neighbors):
            continue
        result[xy]=holy_site_adjacency(rules,neighbors,japanese=japanese,desert_folklore=desert_folklore)
    return result
