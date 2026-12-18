# 官方资料与本机规则文件

[返回目录](README.md) · [只读查询](queries.md) · [社区代码](community.md)

适用于 Windows《文明 VI》1.0.12.74 的常规《风云变幻》开发环境。这里列出相对路径、查找词和验证思路。数据库、安装文件、游戏资产和存档均不随目录分发。

## 版本和开发工具

| 官方入口 | 适用问题 | 使用边界 |
|---|---|---|
| [2K 英文手册](https://downloads.2kgames.com/civilization/vi/manuals/eu/CIV_VI_25TH_ONLINE_MANUAL_ENG.pdf#page=32) | 第 32–33 页讲迷雾、视野与遮挡，[第 50 页](https://downloads.2kgames.com/civilization/vi/manuals/eu/CIV_VI_25TH_ONLINE_MANUAL_ENG.pdf#page=50)讲同种奢侈品和分配 | 基础版设计说明。数值与后续补丁冲突时查实际规则集 |
| [2017 年 2 月开发工具公告](https://support.civilization.com/hc/en-us/articles/37688272651923-Patch-Notes-Feb-23-2017) | ModBuddy 的项目组织、FireTuner 的调试定位、开发资源 | 公告明确当时未附 DLL 源码。此次也未找到 Firaxis 公开授权的 Civ VI 完整 GameCore 源码。没有安装或运行工具 |
| [2020 年 8 月更新](https://support.civilization.com/hc/en-us/articles/37661296703507-Patch-Notes-August-27-2020)及[同年 12 月更新](https://support.civilization.com/hc/en-us/articles/37661096258323-Patch-Notes-December-17-2020) | 免费宜居度、宫殿、满意度档位和负向阈值变化 | 两次改动须按时间顺序看。以本机资料片覆盖后的 Happinesses 和逐城实读为准 |
| [2019 年 4 月更新](https://support.civilization.com/hc/en-us/articles/37662702532499-Patch-Notes-April-2-2019)及[9 月更新](https://support.civilization.com/hc/en-us/articles/39409989034643-Patch-Notes-September-2019-Update) | 强制结束回合、奇观竞建失败后的生产补偿 | 特殊路径单列。不能据此决定普通订单、砍树或单位专属加成的溢出 |
| [官方补丁索引](https://support.civilization.com/hc/en-us/sections/37113420588947-Patch-Notes) | 查某次机制变更属于基础版、资料片还是全部规则集 | 记录补丁标题里的版本日期，帮助站页面更新时间不能代替规则生效日 |

## 从安装根目录定位

下面使用四个缩写。

- **B** 对应 `Base/Assets/Gameplay/Data/`。
- **G** 对应 `DLC/Expansion2/Data/`。
- **U** 对应 `Base/Assets/UI/`。
- **V** 对应 `DLC/Expansion2/UI/Replacements/`。

先查同局加载的 Gameplay 表，再追来源。B 下的行可能被资料片、领袖包、模式和模组覆盖。G 下同时存在以 Expansion1 和 Expansion2 开头的文件，不能按文件名前缀过滤掉前者。UI 文件能指明读的是哪个值，不能单独证明引擎内部运算先后。

| 模块 | 优先定位 | 离线实现要分开的值 |
|---|---|---|
| 数据库结构、速度 | B 的 `Schema/01_GameplaySchema.sql`、`GameSpeeds.xml`、`GlobalParameters.xml`，G 的 `Expansion2_Schema.sql`、`Expansion2_GlobalParameters.xml` | 类型主键、数值字段、同局启用规则、成本倍率、显示取整。临时 Index 不能当跨版本主键 |
| 地图生成与开局 | `Base/Assets/Maps/Utility/MapUtilities.lua`、`Base/Assets/Maps/Utility/AssignStartingPlots.lua`，B 的 `Maps.xml` | 真实 T1 初始投影、生成器候选约束、玩家观察分别保存。只知道种子无法代替同版本实际地图 |
| 移动与视野 | B 的 `Units.xml`、`Routes.xml`、`Terrains.xml`、`Features.xml`、`UnitPromotions.xml`，G 的 `Expansion2_Routes.xml`，U 的 `WorldInput.lua` | `GetMoveToPathEx` 的路径、逐步消耗与真实落点分开。平地、道路桥梁、跨河、占用、控制区和有效视距各自处理 |
| 地块披露 | U 的 `WorldViewPlotMessages.lua`、`ToolTips/PlotToolTip.lua`、`WorldInput.lua` | 当前可见、曾探索、特定敌军可见、资源已揭示分别判定。资源披露查 Hash，资源分配查 Index。地图底表留在世界层 |
| 城市与工格 | U 的 `WorldView/PlotInfo.lua`、V 的 `CitySupport.lua`、`CityPanel_Expansion2.lua` | `MANAGE`、`SWAP_TILE_OWNER`、购地和自然扩边分开。对齐地块、容量、在岗人数、锁数。换工后按对应时点的实际工格入账 |
| 增长、住房和满意度 | B 的 `Buildings.xml`、`Happinesses.xml`，G 的 `Expansion2_Buildings.xml` 和全局参数，V 的 `CitySupport.lua` | `GetGrowthThreshold()` 为总门槛，面板同名字段可为剩余值。供给、需求、厌战、增长修正、非粮修正和住房倍率各存一列 |
| 资源接通和交易 | B 的 `Resources.xml`、`Improvements.xml`，U 的 `Screens/ReportScreen.lua`，V 的 `ReportScreen_Expansion2.lua` | 出产城、交易后可用量、分给哪些城、实际收到多少分开。库存和每轮收入不能互推 |
| 生产、购买和收获 | B 的 `Units.xml`、`Buildings.xml`、`Projects.xml`、`Districts.xml`、`Features.xml`、`Resources.xml`，U 的 `Panels/ProductionPanel.lua` | `CanProduce`、`GetUnitCost`、`GetUnitProgress`、`GetDistrictCost`、`GetDistrictProgress` 分别对应资格、报价与投入。允许训练不等于买得起或能立即出生 |
| 科技、市政、政策 | B 的 `Technologies.xml`、`Civics.xml`、`Policies.xml`、`Governments.xml`、`Modifiers.xml`、`Requirements.xml`，V 的 `GovernmentScreen_Expansion2.lua` | 已解锁、合法槽、已安装、条件满足、实际受益分开。先查修正作用集合和要求，再决定加到城市、订单还是作战单位 |
| 相邻与商路 | B 的 `Districts.xml`，G 的 `Expansion2_Districts.xml`，U 的 `Choosers/TradeRouteChooser.lua` | 相邻加成所需格数、显示整数、原始贡献与区域成本分别计算。商路区分起点、终点、国内外和续约 |
| 总督、时代、外交 | G 的 `Expansion1_Governors.xml`、`Expansion2_Governors.xml`、`Expansion2_Eras.xml`、`Expansion2_DiplomaticActions.xml`，B 的 `DealItems.xml` | 任命、就职、晋升与失效时间分开。城市和玩家修正分开。普通通知、可选回复、实际付费与回执分开 |
| 灾害与战斗 | G 的 `Expansion2_RandomEvents.xml`、`Expansion2_Units.xml`，B 的 `GlobalParameters.xml`、`UnitAbilities.xml`、`UnitOperations.xml`、`Barbarians.xml` | 事件可能性、实际触发与已更新的格值分开。战斗记录基础力、有效力、攻击类型、伤害、城防层、占领和反击。丢失单位不能直接推为阵亡 |

<a id="resource-visibility"></a>

## 资源披露用 Hash，分配明细用 Index

接 [879427f](https://github.com/lemanty/civilization-6-super-ai/commit/879427f)。以下是本机常规《风云变幻》UI 的静态调用链。**地格返回的资源索引是查表入口，不能把它直接当成披露查询的实参。** 同一资源先定位到 GameInfo.Resources 的行，再按具体接口选择字段。

| 用途 | 实参如何取得 | 调用时的对象与用途 |
|---|---|---|
| 地块提示的资源名称 | U 的 `ToolTips/PlotToolTip.lua:74–77,663` 以 row.Index 建立到 row.ResourceType 的映射，用 plot:GetResourceType() 查出类型。V 的 `PlotTooltip_Expansion2.lua:3–16,91–98` 沿用基础 FetchData，取 `GameInfo.Resources[data.ResourceType].Hash` | V 第 164–176 行，当前本地玩家的 GetResources() 调 IsResourceVisible，返回真才加入名称。随后用于提示改良所需科技的 HasTech 取的是**科技**的 Index。资源已披露与已具备改良科技是两步 |
| 地图搜索的资源词 | U 的 `Popups/MapSearchPanel.lua:104–107,577` 也先把索引映射到类型。第 244–248、313–326 行由类型取 pResource，明确传 `pResource.Hash`。V 的 `MapSearchPanel_Expansion2.lua:6–15,75–77` 回调原有取数和搜索词函数 | 有本地玩家时按其资源管理器查询，通过才加入资源类别和名称。无本地玩家时该分支默认允许，不能拿这个例外代表正常玩家观察 |
| 资源受益城 | U 的 `Screens/ReportScreen.lua:1224–1241` 在本地玩家资源页传 `GameInfo.Resources[kResource.ResourceType].Index` 给 GetResourceAllocationCities | 按该玩家的 CityID 找城，逐项看 AllocationAmount。返回条数是受益城记录数，不能替代数量之和，更不能证明当前格已披露 |

**两个容易误判的上下文。** 地块提示 U 第 712–731 行和地图搜索 U 第 691–706 行均可用本地观察者的 IsRevealed 选择已探索格。上表的资源条件则取 Game.GetLocalPlayer()。已探索、当前可见与资源披露要分别核对。提示中无本地玩家时的世界编辑器分支也不用于训练。

V 的 `PlotTooltip_Expansion2.lua` 第 98 行声明的 local resourceHash 只在第 91–187 行的条件块内有效。第 329、412、460 行虽然也写作 IsResourceVisible(resourceHash)，却在该块之外，无法把这些同名引用追溯到第 98 行。只将第 167 行和地图搜索第 320 行作为可追溯的实参证据。不推断其余三处运行时的值，也未证明引擎拒绝 Index、两种输入等价或旧适配器漏报。无需改动接口或新增实机。

<a id="food-readback"></a>

## 哪些粮食读数能独立核对

接 [b52103c](https://github.com/lemanty/civilization-6-super-ai/commit/b52103c)。下面只说明本机 UI 各数的来源，未确认原有记录逐项采到了这些值。

| 量 | 本机读取位置 | 能否作为独立证据 |
|---|---|---|
| 城市毛粮 | V 的 `CitySupport.lua:322` 调用 `pCity:GetYield(YieldTypes.FOOD)`，乘 10 向下取整再除 10 | 原始返回值可与净粮分开读。面板已截到一位，且城市总量包含其他来源，不能直接当普通工格小计 |
| 净粮与存量 | 同文件 484、486、556 行分别读 `GetFood()` 和 `GetFoodSurplus()`，后者进面板前经 Round 保留一位 | 两个引擎读数分别对应库存和净余。不能用本轮净余替代跨轮实际入库，也不能由库存变动反推出唯一净粮 |
| 消耗 | U 的 `Panels/CityPanelOverview.lua:638–642` 用上面两个已处理的每轮数相减，再以负号显示。V 的 `CityPanelOverview_Expansion2.lua:6` 引入上一代文件，`CityPanelOverview_Expansion1.lua:38–39` 仍调用基础绘制函数 | 这条路径没有第三个独立消耗读数。拿面板消耗和毛粮再算净粮会循环验证。若另用已核人口与人均消耗常量计算，应标为规则预测 |
| 在岗格六项合计 | U 的 `Screens/ReportScreen.lua:233,567–599` 在 Lua 中取本城地块，按 `IsPlotWorked` 筛选，再求和 `plot:GetYield`。V 的 `ReportScreen_Expansion2.lua:2` 经上一代引入基础报告 | 可另核工作集合或 UI 汇总函数。该函数没有显式剔除城心。若依据仍是相同格值重加，就没有独立的普通工格结算输出。旅游业另行统计 |

例如毛粮 3、面板净粮 1，面板必显示消耗 −2。再以 3−2＝1 复核，只有代数一致性。若同帧独立确认人口 1、人均消费 2、没有其他消耗修正，可以用规则预测净余 1 与实读净余交叉核对。但消耗分项本身仍没有独立读数。

## 三条具体的查找路线

**本方可见沙漠为什么没有进入工格菜单。** [法国 2 的首城记录](https://github.com/lemanty/civilization-6-super-ai/commit/1c4dfd7)中，原版菜单 5 格，离线 6 格。U 的 `WorldView/PlotInfo.lua:354–420` 先查 MANAGE，再按同一索引取地块、在岗人数、容量及锁数。这里未见按六项产出之和剔除地块的判断。核查时分开管理目标里有没有此格、容量是否大于零、归属与可见筛选是否通过。现有记录缺筛选前的值，不能从这一格推导出所有零产出地块均不可工作。

**政策加成去了哪里。** 从 [只读查询 Q5](queries.md) 查城市规划与殖民的 PolicyModifiers。追到 ModifierType、CollectionType、EffectType、ModifierArguments、双方要求集。再分别对照城市面板生产、队首新增投入、完工结余。如果只有建造开拓者时变化，就不能把加成写成每轮所有项目通用的城市生产。

**资源格为什么看得见却没有宜居度。** 从 Q3 查资源类别、披露条件、地块产出与覆盖容量。再用本局已知信息核改良、落城、有效进口和出口。最后按城市汇总 `GetResourceAllocationCities` 的 AllocationAmount，与 `GetAmenitiesFromLuxuries()` 对照。缺少分配明细就保留未知。水银城心的科技变化不能证明已经给四城分了宜居度。
