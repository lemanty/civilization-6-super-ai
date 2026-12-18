# 规则数据库只读查询

[返回目录](README.md) · [本机文件和官方说明](official.md) · [开源项目与社区实测](community.md)

使用与目标对局**同规则集、同版本、同启用内容**的只读 Gameplay 数据库副本。先确认表名和字段，再选对应查询。只有裁剪过的投影时，缺表记为缺证。不要把前端配置库、基础 XML 或不同 DLC 的缓存当成实局生效数据。下列查询均为独立的 SQLite SELECT，已在本机基础与《风云变幻》建表定义构成的空库中检查，不能替代实际逐轮读数。

<a id="q1"></a>

## Q1　先确认数据可用范围

```sql
WITH required(name) AS (VALUES
 ('Adjacency_YieldChanges'), ('Boosts'), ('Buildings'), ('CivicPrereqs'),
 ('Civics'), ('District_Adjacencies'), ('District_TradeRouteYields'),
 ('Districts'), ('DynamicModifiers'), ('Feature_Removes'), ('Features'),
 ('GameSpeeds'), ('GlobalParameters'), ('Happinesses'), ('ModifierArguments'),
 ('Modifiers'), ('Policies'), ('PolicyModifiers'), ('RandomEvent_Damages'),
 ('RandomEvent_Yields'), ('RandomEvents'), ('RequirementArguments'),
 ('RequirementSetRequirements'), ('RequirementSets'), ('Requirements'),
 ('Resource_Harvests'), ('Resource_YieldChanges'), ('Resources'), ('Routes'),
 ('Technologies'), ('TechnologyPrereqs'), ('Terrains'), ('Units'), ('Units_XP2')
)
SELECT r.name, COALESCE(m.type, 'missing') AS object_type
FROM required r LEFT JOIN sqlite_master m
  ON m.name = r.name COLLATE NOCASE AND m.type IN ('table','view')
ORDER BY r.name;
```

```sql
SELECT GameSpeedType, CostMultiplier FROM GameSpeeds ORDER BY GameSpeedType;
```

首条查询逐项列出其余查询直接依赖的 34 个表名，缺少的标为 missing。即便全部存在，也只说明对象名称齐全，不能保证列、视图依赖、数据行和启用规则正确。表中有联机速度不代表某局采用联机速度。实际速度来自同局配置。

<a id="q2"></a>

## Q2　出生、移动、视距和战略资源

```sql
SELECT u.UnitType, u.Domain, u.FormationClass, u.BaseMoves, u.BaseSightRange,
       u.ZoneOfControl, u.IgnoreMoves, u.Cost, u.CostProgressionModel,
       u.CostProgressionParam1, u.PrereqPopulation, u.PopulationCost,
       u.BuildCharges, u.StrategicResource, x.ResourceCost,
       x.ResourceMaintenanceType, x.ResourceMaintenanceAmount
FROM Units AS u LEFT JOIN Units_XP2 AS x ON x.UnitType = u.UnitType
WHERE u.UnitType IN ('UNIT_SETTLER','UNIT_BUILDER','UNIT_WARRIOR',
                     'UNIT_SCOUT','UNIT_HORSEMAN','UNIT_SWORDSMAN')
ORDER BY u.UnitType;
```

```sql
SELECT TerrainType, MovementCost, Impassable, Water, Hills, Mountain,
       SightModifier, SightThroughModifier, DefenseModifier
FROM Terrains ORDER BY TerrainType;
```

```sql
SELECT FeatureType, MovementChange, Impassable, SightThroughModifier,
       DefenseModifier, Removable, RemoveTech
FROM Features WHERE FeatureType IN
 ('FEATURE_FOREST','FEATURE_JUNGLE','FEATURE_MARSH','FEATURE_FLOODPLAINS')
ORDER BY FeatureType;
```

```sql
SELECT RouteType, MovementCost, SupportsBridges, PrereqEra
FROM Routes ORDER BY RouteType;
```

还要保留起止格、出发边河流、道路连通、剩余移动力及有效修正。移动耗费、可见距离、远程射程是三个不同的量。开拓者的训练门槛和完工扣人各查一列。

<a id="q3"></a>

## Q3　资源披露、基础产出和宜居度

```sql
SELECT r.ResourceType, r.ResourceClassType, r.PrereqTech, r.PrereqCivic,
       r.Happiness, y.YieldType, y.YieldChange
FROM Resources AS r LEFT JOIN Resource_YieldChanges AS y
  ON y.ResourceType = r.ResourceType
WHERE r.ResourceType IN ('RESOURCE_IRON','RESOURCE_MERCURY','RESOURCE_RICE',
                         'RESOURCE_WHEAT','RESOURCE_CLOVES')
ORDER BY r.ResourceType, y.YieldType;
```

```sql
SELECT HappinessType, MinimumAmenityScore, MaximumAmenityScore,
       GrowthModifier, NonFoodYieldModifier
FROM Happinesses ORDER BY MinimumAmenityScore;
```

```sql
SELECT BuildingType, Housing, Entertainment, Maintenance
FROM Buildings WHERE BuildingType IN
 ('BUILDING_PALACE','BUILDING_GRANARY','BUILDING_MONUMENT','BUILDING_ZOO')
ORDER BY BuildingType;
```

资源和产出是一对多。若某种奢侈品关联两行产出，不能把 Happiness 加两次。资源披露、接通、贸易后持有和城市实收要分开。满意度用实际供给减需求查档，住房另记。

<a id="q4"></a>

## Q4　成长、扩边和战斗的常量

```sql
SELECT Name, Value FROM GlobalParameters
WHERE Name IN ('CITY_FOOD_CONSUMPTION_PER_POPULATION','CITY_POP_PER_AMENITY',
 'CITY_AMENITIES_FOR_FREE','CITY_GROWTH_THRESHOLD','CITY_GROWTH_MULTIPLIER',
 'CITY_GROWTH_EXPONENT','CITY_MIN_RANGE','CITY_MAX_BUY_PLOT_RANGE',
 'PLOT_INFLUENCE_MAX_ACQUIRE_DISTANCE','GAME_COST_ESCALATION',
 'COMBAT_BASE_DAMAGE','COMBAT_MAX_EXTRA_DAMAGE','COMBAT_POWER_SCALING',
 'COMBAT_MINIMUM_DAMAGE','COMBAT_DEFENSE_DAMAGE_PERCENT_MELEE',
 'COMBAT_DEFENSE_DAMAGE_PERCENT_RANGED','COMBAT_DEFENSE_DAMAGE_PERCENT_BOMBARD')
ORDER BY Name;
```

先保留参数原值。指数、百分数和成本不能一律转整数。表中有伤害系数，仍需从同条件记录区分伤害随机量、最小值、城防层和生命层。

<a id="q5"></a>

## Q5　政策、效果对象与触发要求

```sql
SELECT p.PolicyType, p.PrereqCivic, p.GovernmentSlotType,
       pm.ModifierId, m.ModifierType, d.CollectionType, d.EffectType,
       m.OwnerRequirementSetId, m.SubjectRequirementSetId, a.Name, a.Value
FROM Policies AS p
LEFT JOIN PolicyModifiers AS pm ON pm.PolicyType = p.PolicyType
LEFT JOIN Modifiers AS m ON m.ModifierId = pm.ModifierId
LEFT JOIN DynamicModifiers AS d ON d.ModifierType = m.ModifierType
LEFT JOIN ModifierArguments AS a ON a.ModifierId = m.ModifierId
WHERE p.PolicyType IN ('POLICY_URBAN_PLANNING','POLICY_COLONIZATION','POLICY_DISCIPLINE')
ORDER BY p.PolicyType, pm.ModifierId, a.Name;
```

```sql
WITH relevant AS (
 SELECT m.OwnerRequirementSetId AS id FROM PolicyModifiers p
 JOIN Modifiers m ON m.ModifierId = p.ModifierId
 WHERE p.PolicyType IN ('POLICY_URBAN_PLANNING','POLICY_COLONIZATION','POLICY_DISCIPLINE')
 UNION
 SELECT m.SubjectRequirementSetId FROM PolicyModifiers p
 JOIN Modifiers m ON m.ModifierId = p.ModifierId
 WHERE p.PolicyType IN ('POLICY_URBAN_PLANNING','POLICY_COLONIZATION','POLICY_DISCIPLINE')
)
SELECT s.RequirementSetId, s.RequirementSetType, r.RequirementId,
       r.RequirementType, r.Inverse, a.Name, a.Value
FROM relevant q JOIN RequirementSets s ON s.RequirementSetId = q.id
JOIN RequirementSetRequirements sr ON sr.RequirementSetId = s.RequirementSetId
JOIN Requirements r ON r.RequirementId = sr.RequirementId
LEFT JOIN RequirementArguments a ON a.RequirementId = r.RequirementId
ORDER BY s.RequirementSetId, r.RequirementId, a.Name;
```

第二条只查直接要求。若参数另指 ModifierId 或下层要求集，按其标识继续追踪。没有直接要求行不能推出无条件生效。是否已装卡、修正作用于哪些城市或单位、队首是否匹配，仍要看当轮状态。

<a id="q6"></a>

## Q6　科技和市政进度

```sql
SELECT 'TECH' AS kind, t.TechnologyType AS item, t.Cost, p.PrereqTech AS prerequisite
FROM Technologies t LEFT JOIN TechnologyPrereqs p ON p.Technology = t.TechnologyType
UNION ALL
SELECT 'CIVIC', c.CivicType, c.Cost, p.PrereqCivic
FROM Civics c LEFT JOIN CivicPrereqs p ON p.Civic = c.CivicType
ORDER BY kind, item, prerequisite;
```

```sql
SELECT BoostID, TechnologyType, CivicType, Boost, TriggerId, NumItems, RequirementSetId
FROM Boosts WHERE TechnologyType IS NOT NULL OR CivicType IS NOT NULL
ORDER BY TechnologyType, CivicType, BoostID;
```

树节点按类型去重，不能对多前置连接行计数或重复加成本。尤里卡、鼓舞、时代差、速度、已经完成的项目及当前库存另取。查表结果无法证明科技和市政何时刷新区域报价。

<a id="q7"></a>

## Q7　区域相邻、报价、收获和商路

```sql
SELECT d.DistrictType, d.Cost, d.CostProgressionModel, d.CostProgressionParam1,
       d.RequiresPopulation, a.ID, a.YieldType, a.YieldChange, a.TilesRequired,
       a.AdjacentTerrain, a.AdjacentFeature, a.AdjacentDistrict, a.AdjacentRiver,
       a.OtherDistrictAdjacent, a.PrereqTech, a.PrereqCivic
FROM Districts d LEFT JOIN District_Adjacencies da ON da.DistrictType = d.DistrictType
LEFT JOIN Adjacency_YieldChanges a ON a.ID = da.YieldChangeId
WHERE d.DistrictType IN ('DISTRICT_CAMPUS','DISTRICT_COMMERCIAL_HUB',
                          'DISTRICT_INDUSTRIAL_ZONE','DISTRICT_HARBOR')
ORDER BY d.DistrictType, a.ID;
```

```sql
SELECT 'FEATURE' AS kind, f.FeatureType AS item, f.YieldType, f."Yield" AS base_amount,
       t.RemoveTech AS prerequisite
FROM Feature_Removes f JOIN Features t ON t.FeatureType = f.FeatureType
UNION ALL
SELECT 'RESOURCE', ResourceType, YieldType, Amount, PrereqTech FROM Resource_Harvests
ORDER BY kind, item, YieldType;
```

```sql
SELECT DistrictType, YieldType, YieldChangeAsOrigin,
       YieldChangeAsDomesticDestination, YieldChangeAsInternationalDestination
FROM District_TradeRouteYields ORDER BY DistrictType, YieldType;
```

相邻行按规则 ID 核对，区域基础成本只记一次。放置锁价、是否六折、显示截断与实际队列增量分列。移除地貌和收获资源可能作用于同一格，动作和基础值分开。商路先区分国内、国际以及起终城市。

<a id="q8"></a>

## Q8　灾害与灾后格值

```sql
SELECT e.RandomEventType, e.Severity, y.FeatureType, y.YieldType,
       y.Percentage, y.Amount, y.Turn, y.ReplaceFeature
FROM RandomEvents e JOIN RandomEvent_Yields y ON y.RandomEventType = e.RandomEventType
ORDER BY e.RandomEventType, y.FeatureType, y.YieldType, y.Turn;
```

```sql
SELECT RandomEventType, DamageType, Percentage, MinHP, MaxHP, MinTurn, MaxTurn
FROM RandomEvent_Damages ORDER BY RandomEventType, DamageType;
```

事件产出与伤害各是一对多，直接按事件类型互连会放大行数。规则只给可能变化，不能据此向已更新的地块再次加值。恢复或重复读取时检查同一格最终六项，再按对应结算时点的实际工格入账。
