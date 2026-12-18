# 文明 VI 机制核查笔记

<a id="luxury-201"></a>

## 2026-12-18｜201-C 奢侈品要分清出产、持有与受益城市

接 7644642。以下限普通法日城市、普通每种覆盖四城的奢侈品，无特殊修正。本机 1.0.12.74 基础 `Resources.xml:182–185` 柑橘、可可、咖啡、棉花的 Happiness 均为 4。第 208、211–212 行香水、肉桂、丁香为 6，不套四城上限。

| 已知条件 | 能推出什么 |
|---|---|
| 新城直接建在已揭示普通奢侈品上 | [2020 年 CivFanatics](https://forums.civfanatics.com/threads/settling-on-a-luxury.665226/)与[首轮坐糖的讨论](https://www.reddit.com/r/CivVI/comments/1r5vj5r/)支持落城即接通，无需等种植园科技。作为资源来源候选，未确认本机同轮刷新时点，不能直接记为该城专享。 |
| 仅扩边取得普通未改良资源格 | [GS 资源](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/world-2/)和[宜居度来源](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-17/)要求有效改良。工格有额外金币、有人工作均不能替代接通。该格自身供给为 0，别处或进口同类另查。 |
| 同种第二份 | 每种对单城至多 1。两份都留用也不能再供另四城。若第一份已出口，第二份可能恢复国内可用的一份。只剩一份时再出口可能失去该种国内收益。实际按生效交易后的可用量判断。 |
| 跨城分配 | 自动优先有需要的城市，产地不保证优先。[玩家分配讨论](https://www.reddit.com/r/CivVI/comments/1hg18xb/)与百科一致。若已确认国内一份可用且常规自动分配完成，1 至 4 个合资格城市预期各 +1，单城也只有 +1。五城最多四城获益，不能据产地或同分顺序指定落选城。 |

**少城时可核的下界。** 已知合资格城市 N，已确认一种资源分配总量 K，则任一城该种贡献至少为 max(0, K−(N−1))，至多为 min(1,K)。N=K=3 时每城必有 1；N=5、K=4 时单城仍可能为 0。若只见资源格，连 K 都未确认，不能将四城容量直接当受益数。该界只适用于奢侈品分项，不能取代含厌战等扣减的净供给。

**本机取值优先顺序。** `DLC/Expansion2/UI/Replacements/ReportScreen_Expansion2.lua:138–154` 按城调用 `GetResourcesExtractedByCity` 列产出；`DiplomacyDealView.lua:1328–1346` 在 `GetResourceAmount` 后还查交易项是否有效。可售、产出、进口和生效出口不能简单相加。原版 `Base/Assets/UI/Screens/ReportScreen.lua:1224–1241` 直接读取 `GetResourceAllocationCities(resource.Index)` 的 CityID 和 AllocationAmount，再按稳定城市身份核 GS `CitySupport.lua:526–529` 的 `GetAmenitiesFromLuxuries()` 和总供需。若已知本城奢侈品分项可直接使用，不再加产地一次。591 城轮仅需求已知的结论不因本表改变。

<a id="amenity-201"></a>

## 2026-12-18｜201-C 宜居度需求随奇数人口上升，宫殿影响供给

接 91deade、8439123。本机 Windows Steam 1.0.12.74（1331792）《风云变幻》普通城市。基础 `Base/Assets/Gameplay/Data/GlobalParameters.xml:104` 每两人一点，`DLC/Expansion2/Data/Expansion2_GlobalParameters.xml:46` 将每城免费值从 1 改为 0。[GS 宜居度](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-16/)从第一人开始。普通需求为人口除以 2 向上取整。**首都也算同样需求。** 基础 `Buildings.xml:98` 宫殿娱乐 1 经 `Expansion2_Buildings.xml:116–121` 更新为 **2**，与 [GS 宫殿](https://civilopedia.app/civilization/6/gathering-storm/en-US/buildings/building-palace/)一致。[官方补丁](https://support.civilization.com/hc/en-us/articles/37661296703507-Patch-Notes-August-27-2020)增加的 1 已含在 2 里。核实际宫殿，勿给所有原首都再加一份。

| 人口 | 需求 | 仅有宫殿供给时的差额 | 若供给为零的差额 |
|---|---:|---:|---:|
| 1–2 | 1 | +1 | −1 |
| 3–4 | 2 | 0 | −2 |
| 5–6 | 3 | −1 | −3 |
| 7–8 | 4 | −2 | −4 |

**最少读数。** `Base/Assets/UI/CitySupport.lua:526–535,556–574` 分列实际供给、需求、娱乐来源、非粮和增长修正、住房倍率等。供给未知就只能报需求。固定供给 1，人口 2→3 时由满足转为缺 1；固定供给 0 时同样增人仅从缺 1 到缺 2，两者均为非粮 −10%、增长 −15%，看倍率会漏掉需求变化。开拓者完工 3→2 可跨需求边界，2→1 不跨。若同轮再长回，轮首读数不能证明结算中何时重算。

**已有同城交叉证据。** 法国 2 第三城 T43–45 两人、0/1，两块 1 粮 2 锤格，非粮 −10%、增长 −15%。城心 1、工格 4、城市规划 1 共 6 锤，实读 1383/256，符合 1536−floor(153.6)；直接将 5.4 四舍五入到 1/256 则只有 1382/256。粮仓完成后毛粮 4→5，净粮 0→1，存粮 170/256→388/256，实际增 218/256。

**正增长的取整候选。** 同局第二城 T30→31 完工后净余 3，库存 150/256→804/256，实增 654/256，下一轮重复。若只有同档增长修正，先算倍率 256−floor(256×15%)=218 再乘 3 得 654，先乘 3×0.85 再按 1/256 四舍五入仅 653。两城均缺住房实读，第二城还缺当轮直接倍率，只能作为判别线索。不能把同一种先算倍率的办法直接套到非粮扣减，6×(256−25)=1386 与实读 1383 不符。

**住房与负粮的对照。** 普通非占领城，忠诚无惩罚、无其他增长修正。原版 `DLC/Expansion2/UI/CityBanners/CityBannerManager.lua:1038–1044` 在增长分支先合并宜居和其他增长，再乘住房；饥荒分支直接显示负盈余。按 [GS 增长](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-12/)，缺 1 宜居且净粮 +4，住房余量 ≥2、1、0 时，面板增长预计分别约 3.4、1.7、0.85，非粮倍率相同。改为净粮 −2、库存充足未掉人，饥荒显示应为 −2，不能拿正增长折扣缩小赤字。库存仍需同阶段相邻实读，UI 两位小数不代替底层结算。

**JP1 的定量限制。** 8439123 四对同址人口依序 (5,3,6,6)→(5,2,7,7)，需求 (3,2,3,3)→(3,1,4,4)，合计 11→12。逐城变化 0、−1、+1、+1。五人口城需求不变，已知换格可解释锤 +3、金 −4。其余三城都跨需求边界，合计多 9 锤仍须先分解基础产出，再查实际供给与倍率。不能按全帝国人口一次取整，也不能从总增量反推奢侈品分配。

<a id="loyalty-start-199"></a>

## 2026-12-18｜199-C 普通新建城初值为 100，FR1 T6 是否仍满缺独立读数

接 1ce4576。Windows Steam 1.0.12.74（1331792）风云变幻。以下路径相对 `DLC/Expansion2/`。只认建城时的初值，不将其作为每轮缺值的替代。

| 事件 | 安装表依据与适用边界 |
|---|---|
| 正常开拓者首次建立首都 | `Expansion2.modinfo:59,103` 引入两份参数表。`Data/Expansion1_GlobalParameters.xml:99,109` 与 `Data/Expansion2_GlobalParameters.xml:184,194` 均为 `LOYALTY_START=100`、`LOYALTY_MAXIMUM=100`。支持普通建城瞬间满值，不能保证首次结算后仍满。 |
| 已有城市易主 | 后表第 170–178 行，战斗转移、原主战斗夺回、占领前所有者战斗夺回的参数均为 50。解放、文化身份转移另列 100。要有实际事件分类，不能用“首都”字样决定。 |
| 同址重建或重载 | 确认旧城消失且有新建城事件时，按新身份重新起算。同址改名、迁都、读档、旧城暂缺后再出现都不构成建城证据。无来源保留未知。 |

**为什么首轮可能下降。** [GS 忠诚度概念](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/loyalty-1/)和后表第 36–42、186–192 行给首都每人口额外压力 1，常规九格内人口压力受距离影响，每轮该项上限幅度 20。首都本身没有由此获得恒满保证。若邻近外来压力等负项超过正项就可能降。第 164–168 行另有创教后信仰不符 −3、饥荒 −4，`Data/Expansion1_Happinesses.xml:5–11` 里不满意 −3、更低档 −6。负项单独出现也不等于一定下降。FR1 早期正余粮、T5–7 宜居中性不能证明全部压力非负，未观察到外国城也不证明九格内没有压力。

**最少独立证据。** 同城、同所有者、同计入时点，`city:GetCulturalIdentity()` 的原始 `GetLoyalty()` 等于 `GetMaxLoyalty()` 可确认该帧满值。若从建城推算，须从已知初值连续覆盖到目标时点，有每次实际忠诚净变动或足够的非负下界，同时排除易主和即时扣减。缺任一段则留未知。城市界面 `UI/Additions/CityPanelCulture.lua:88–108,132–149` 提供当前值、上限、级别、每轮变化与来源，但悬停数字会取一位小数。`UI/Additions/LoyaltySupport.lua:25–35` 的“已满”提示按转化趋势与剩余轮数生成。只见无惩罚档、正趋势、显示 100.0 或纪念碑产出都不足以独立证明原始数值相等。

**当前证据。** ea382ae 没有提供 FR1 T6 的独立忠诚原值或 T1 到该帧的完整变动。既有法国 2 [双日志回执](OFFLINE_SIM_COLLABORATION.md)显示首笔纪念碑文化增量进入 T6→T7 市政结算，法典 9.78125 与仅静态文化的 8.78125 相差 1。它支持分别核城市面板与玩家入账时点，不能把另一个城市的市政进度当作 FR1 忠诚读数。

<a id="monument-199"></a>

## 2026-12-18｜199-C 纪念碑的额外文化要分两本账

接 d7b862f、a5fec8c、ea382ae。Windows Steam 1.0.12.74（1331792）《风云变幻》。**FR1 T6、T7 本城已读到额外 1，原因与满忠诚纪念碑相符。缺忠诚度和玩家进度时，不能把条件吻合当成独立的满忠诚实测。**

**何时加。** `DLC/Expansion2/Data/Expansion1_Buildings.xml` 第 155–159、203–204、404–406、731–738、1252–1253、1404–1405 行将静态文化设为 1，另挂本城产出修正，要求 `REQUIREMENT_CITY_HAS_FULL_LOYALTY`，增加 1 点 `YIELD_CULTURE`。与 [GS 纪念碑](https://civilopedia.app/civilization/6/gathering-storm/en-US/buildings/building-monument/)相符。这是本城普通文化来源，无单独的双份市政奖励。判断满值要比 `GetLoyalty()` 和 `GetMaxLoyalty()`，见 `UI/Additions/CityPanelCulture.lua` 第 88–94 行。99 与 100 同在最高档，只有后者满足最大值 100；忠诚趋势为正也不能替代满值。

**FR1 的两个预测。** 固定既有工格、无其他倍率、同一生效截面：

- **扩边。** 依 B 版 T4 结算余 0.1875，T5、T6、T7 结算分别加 2.296875、2.296875、2.59765625，合计余 7.37890625。若三次均触发额外 1，T7 结算到 10.37890625，扣 10 后 T8 开场应余 0.37890625。若只触发两次则为 9.37890625，仍差 0.62109375。实际 T8 可管理格增加支持前一解释，但缺原版扣费，不能指定取得哪一格。核本城 `GetCurrentCulture()` 变化加当轮实扣，不能只比菜单大小。
- **市政。** [文化与市政](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/culture-1/)按玩家文化推进。预计这 1 点也进入玩家文化一次，扩边扣 10 不应从市政进度扣 10。选无鼓舞、结转、切换、完工及其他来源变化的相邻两帧，核 `player:GetCulture():GetCultureYield()` 与同项 `GetCulturalProgress(id)` 差分。若两次实际入账均含奖励，应较静态版多 2；若本城有而玩家未计，玩家差为 0。不同步先查取值相位。原版接口见 `DLC/Expansion2/UI/Replacements/TopPanel.lua:113`、`Base/Assets/UI/LaunchBar.lua:552–555`。不能用 B 的展示值 2.297 代替实机玩家读数。

**增长与产出。** [本机四档复算](https://github.com/lemanty/civilization-6-super-ai/commit/0aee9a3)优先于百科简述。忠诚度 76–100、51–75、26–50、0–25 的产出修正依次为 0、−25%、−50%、−100%，增长系数 1、0.75、0.25、0；0 时还涉及易主。不能把增长系数直接乘毛粮，也未由表证实低忠诚对毛粮的全部作用顺序。宜居度独立。基础 `Happinesses.xml:17–23` 合并 `DLC/Expansion2/Data/Expansion2_Buildings.xml:463–515` 后，余量 −1、0、+3、+5 的非粮修正为 −10%、0、+10%、+20%，增长修正为 −15%、0、+10%、+20%。城市文化和生产都属非粮；不要再对已修正的城市面板或帝国合计乘一遍。孤立 −1 档，基础 10 锤、净余 4、无住房等限制，预期 9 锤、仍净余 4、正增长约 3.4。需核毛粮、消耗、实际入库和修正，不能把净粮字段换成增长。FR1 T6 同为 7 锤且实机宜居修正为零，单靠宜居度解释不了多出的 1 文化。

**JP1 同为四城的约束。** 27→39 锤增幅 44.44%。若 A 全城非粮修正为零且没有其他修正、各城基数不变，B 即使全到 +20% 也只有约 32.4 锤，尚差约 6.6。A 若已有负修正则该上界不成立。净金 9→5 方向相反，更需按同址核所换工格的锤与金、人口和非粮修正，再拆玩家额外收支。仅凭四城合计不能断言丢了某个倍率。

<a id="parallel-settlers-198"></a>

## 2026-12-18｜并行开拓者先判是否完工，才有减员留格样本

接 072a9fe、e09e8e9。原版 3 + 20 + 12 + 5 = 40 个他城在产而本城仍有报价的城轮，35 次选勇士、5 次选粮仓，实际并行下单样本为零。新离线策略仍避开同类在产，18 次替换中 12 个建城、4 个在图、2 笔未完，也不能识别并行重报价。

[2025 年两城同轮造开拓者的玩家讨论](https://www.reddit.com/r/CivVI/comments/1kop3iu/)有两条可分开的说法：先完工会让另一城在产项目变贵，城市按建城先后结算。前者有玩家描述另一城剩余轮数增加，后者没有提供顺序对照。均缺原始进度和版本，不能据此固定城号、建城顺序或取消串行保护。本机 `Base/Assets/Gameplay/Data/Units.xml` 第 751 行开拓者基础 80、前件增量 30，联机报价每档差 15。面板 `Base/Assets/UI/CitySupport.lua` 第 249–250 行按当前队列 GetUnitCost 计算进度比例，未说明引擎何时更新分母。

**最有区分度的已有记录应满足什么条件。** 假设两城实际都接到报价 55 的开拓者，均有足够人口、无免扣人或出生阻塞。当轮计入修正和结转后，甲恰到 55，假设甲先完成。乙的累计有效投入取下面两种情况。数字是推演，未要求另跑。

| 乙累计投入 | 接单后始终锁价 | 当轮统一用旧价，下一轮更新在产单 | 甲完成后立即按新价核乙 |
|---|---|---|---|
| 54 | 下轮 54/55 | 下轮 54/70 | 下轮 54/70 |
| 55 | 乙也完工并扣人 | 乙也完工并扣人 | 乙下轮 55/70，不扣人 |

两种读数合用才能把三种解释分开。乙在 55 至 69 之间最适合观察同轮完工差；已到 70 时即使涨价仍可完工。只见同轮两次出生不能排除涨价。遇到乙没撤锁时，先核新单位身份、实际分母和人口事件，别让未完工的城进入撤锁统计。城市身份与处理顺序单独留证。

<a id="builder-198"></a>

## 2026-12-18｜198-C 建造者报价、民用占位和用量

接 072a9fe。FR2 T6 同条件原版的四项报价优先。先只看建造者这一缺项。

- **一人口也能生产。** 本机 `Base/Assets/Gameplay/Data/Units.xml` 第 751–752 行相邻两项都属于民用编制。开拓者才列人口门槛 2 和消耗 1。建造者的前置人口、消耗人口、科技、市政、区域和战略资源均未设，维护和强制购买默认 0。风云变幻 `Expansion2_Units.xml` 第 380–381 行另限经验与编队。故不能用开拓者门槛排除建造者，也不应触发开拓者减员撤锁。军事驻军本身与建造者不同层，民用落点已有开拓者或建造者则单列风险。训练能否下单与出生能否落位仍分开。
- **成本和计数分开。** 建造者基础 50，`COST_PROGRESSION_PREVIOUS_COPIES` 参数 4，`GameSpeeds.xml` 第 55–58 行联机倍率 50%。[GS 文明百科](https://civilopedia.app/civilization/6/gathering-storm/en-US/units/unit-builder/)给基础值，[多人战报](https://sullla.com/Civ6/PBEM1-2.html)与[论坛逐件举例](https://forums.civfanatics.com/threads/great-bath.681327/)支持标准速度 50、54、58。无额外修正时联机候选为 (50 + 4n) × 0.5 = 25 + 2n，即 25、27、29、31。仅首件 25 有本次本机报价。n 表示引擎计入的既往建造者件数，不能用当前存活数、剩余使用次数、开拓者件数或城市数替代。若 n=0 而另一城有 40/100 的开拓者在产，不能据此把建造者加价到 27。购买、赠送、俘获是否计入、两城同类在产何时重报价均未定。
- **进度和使用次数分开。** 基础 2 移动、3 次使用。本机 `Policies.xml` 第 2229–2236 行 Ilkum 对建造者生产加 30%，第 1049–1050、3503–3505 行 Serfdom 对受影响新单位加 2 次使用。前者不能直接改标价，后者不表示生产了额外两件。T6 无市政不套用。原版报价和进度可分别读 `GetUnitCost`、`GetUnitProgress`，见 `ProductionPanel.lua` 第 2126–2127 行。
- **上限证据。** `Schema/01_GameplaySchema.sql` 第 170–174 行的 `MaxUnits` 属于 AI 行动编组表 `AiOperationTeams`，并非玩家生产上限。未找到该常规单位独立全局限额的依据。现有串行保护不能写成原版互斥规则。

**最小判据。** 若已有同条件读数，一城先交付首个建造者，另一城随后首次读到 27 才支持跨城共享该笔计数。若该城在首件交付前已经在产，应另看其原进度和交付后分母，不能由新单报价推断旧单也重定价。恢复与重试时以一次实际交付对应一次身份登记为准。FR2 29 次兜底里，17 次单项中 16 次涉他城在产，另有 2 次双项涉同轮预留。18/29 可归为相关情形，不代表增加建造者后必改 18 单。按原低价排序，勇士 20 仍低于建造者 25。

<a id="train-buy-197"></a>

## 2026-12-18｜197-C 下单前能否识别驻军冲突

接 51ab9cf、add1332。**能分开查询训练和购买的当前资格，并在原版返回理由时识别占位冲突。没有证据表明每笔有未来堵塞风险的训练单都会提前报错。** 本机 `Base/Assets/UI/Panels/ProductionPanel.lua` 给出以下读取路径。

| 操作 | 面板能否列出 | 是否可执行及原因 |
|---|---|---|
| 生产普通单位，第 2113–2130 行 | 排除 `MustPurchase`，以单位 Hash 和标准编制组成参数 p，查 `buildQueue:CanProduce(p, true)` | `buildQueue:CanProduce(p, false, true)` 返回资格和结果，禁用时取原因。成本、在产进度分别读。 |
| 直接购买，第 1632–1654 行 | 以单位 Hash 和货币种类组成参数 q，查 `CityManager.CanStartCommand(city, PURCHASE, true, q, false)` | 同一命令换为 `false, q, true` 取资格及原因，还要单独查 `CanAfford`。不能把有钱等同于有合法落点。 |

第 1574–1577 行共同读取 `CityCommandResults.FAILURE_REASONS`。本机 `Base/Assets/Text/en_US/InGameText.xml` 第 1701–1702 行有同类单位过多提示 `LOC_CITY_UNIT_STACK_ILLEGAL`。它与第 1683–1687 行训练所需区域被**敌军**占领的提示不同。静态文本只能确认该提示存在。没有实际原因记录时，不能靠驻军坐标反填提示，缺目标也不能当作已收到禁用理由。

**军营证据分级。** 本机 `Base/Assets/Gameplay/Data/Districts.xml` 第 46 行军营为 `MilitaryDomain="DOMAIN_LAND"`，`Units.xml` 第 772 行勇士为陆地战斗类，无必需军营字段。[2020 年购买陆军案例](https://steamcommunity.com/app/289070/discussions/0/4052614347231523581/)里玩家确认各城都有驻军，只有另有军营的城能用信仰购买战斗单位，其他城显示上述同类过多提示。军营优先、满后改城心是回复者解释，缺同版本对调读数。[2019 年风云变幻实况 31:37 起](https://www.youtube.com/watch?v=2zngSsCVwNg&t=1897s)的[时间轴转写](https://nlquotes.com/video/2zngSsCVwNg)也记录该提示，但话题是开拓者，未凭画面核定命令类型，仅佐证提示实际出现。

**FR2 的判据。** T53 新单的试算是 7 + 15 − 20 = 2，未成功结算。新单前另有开拓者可选，改选属于策略避堵。另一分支 T54 已有勇士投入 15/20，T55 只差 5。后者即使此时购买禁用也不能撤单、丢掉 15 或断言最多只能留 19。四开发图 216 个原版在造勇士城轮里同城心己方勇士占位为零，不能据此推出训练前必禁。仅在同城同帧有明确训练资格及理由时才归类为训练入口冲突，后续出生位置、扣锤和回合阻塞仍须分列。

<a id="starting-tiles-196"></a>

## 2026-12-18｜196-C 的首圈水格可能占用文化扩边次数，先查建城授地

接 357bac5。**初始授地有单独参数。** 本机 `Base/Assets/Gameplay/Data/Civilizations.xml` 第 147、151 行法国和日本均从 `CIVILIZATION_LEVEL_FULL_CIV` 开始，第 190 行该级别 `StartingTilesForCity="6"`，与能否按文化、金币扩边分列。相邻两行的部落为 0、城邦为 5，不套到法日。第 500–501 行另有调整城市地块数的修正项。不能把 6 当成所有版本、所有文明必定新增的陆格数。

[中文维基建城说明](https://civ6.huijiwiki.com/wiki/城市)称建城时取得周围地块。[CivFanatics 旧版存档讨论](https://forums.civfanatics.com/threads/city-state-border-growth.622338/)中城邦五格加城心的解释支持参数不含城心，但讨论对象是城邦，不能直接证明法日首圈选格。结合六边形几何，普通无主首圈六格齐全时，优先假设城心另计，六邻含海岸随建城取得。安装字段只给数量，未规定格序、水格例外、他城已拥有时是否补格或同轮菜单刷新时点。

**能改变后续工格的条件。** 假设一座新城周围五块普通陆地、一块普通海岸全无主且六格均已可见。城心计入后，含海岸方案和只取陆地方案的计分陆地同为 6，但领土为 7 对 6。若本应初始取得的海岸后来才作为第一笔文化扩边取得，按现用 5、10 两档近似，累计文化 5 到不足 15 时，原本可多得的下一格可能尚未进入菜单。若后续策略保持不变，每错占一笔会同时改变后续费用档位和候选集合。不能据此把 FR1 的 C 延误直接归给水格。

**复算。** FR1、FR2、JP1、JP2 依次用终点陆地减本分支文化取得的非水格，得到 41−14、31−9、44−16、36−10，即 27、22、28、26，合计 103。575176c 对照同算为 27、26、28、25，合计 106。两版终点陆地合计从 164 降至 152，其中 9 格来自文化新增陆格减少，余 3 格来自其他净变化，不能把 12 格都归因于拿水格。最有区分度的是同一城落城前无主海岸的归属、落城后第一份归属与首次文化扣费对象。仅看陆地总数或首次工作轮均分不出授地时点。

<a id="fr2-t53-spawn"></a>

## 2026-12-18｜FR2 T53 军事出生受阻，先核穿越，再区分完工与结束回合

接 4042010。**目前只确定离线领土视野开启分支在出生前拒绝。** 原版有“移开重叠单位”的专门回合阻塞类型。暂时同格、随后要求分开的解释有证据，不能据此认定 FR2 必然完工，更不能把永久同层叠停当作合法。

1. **六邻格都不能停，仍可能有出口。** [2K 英文手册第 71 页 Stacking Limitations](https://cdn.cloudflare.steamstatic.com/steam/apps/289070/manuals/CIV_VI_25TH_ONLINE_MANUAL_ENG.pdf?t=1663263035#page=71)允许在行动力够走完整段时穿过单位，限制同类叠停。本机 `Base/Assets/Gameplay/Data/Units.xml` 第 772 行勇士是陆地战斗类，基础移动 2。若 T53 城心勇士实际余 2，经过己方战斗单位占据的普通平地，到另一空平地，两段代价 1 + 1，无遮挡、无河、无敌方控制区，则存在一步指令可达的二环终点。第一段不落单、不挪友军。第二段改为代价 2 且无减免则 1 + 2 > 2。28 个同层单位甚至足以覆盖一、二环和城心共 19 格，但总数不能给出具体分布。先分辨“合法移动为零”查了六邻停点还是完整可达终点，并核当时余步。能走也不代表策略已这样走。
2. **占位限制作用在哪个阶段。** 本机 `Base/Assets/Gameplay/Data/GlobalParameters.xml` 第 448 行 `PLOT_UNIT_LIMIT=1`。另有 `Base/Assets/UI/ActionPanel.lua` 第 100、575–579 行把 `ENDTURN_BLOCKING_STACKED_UNITS` 映射到移开堆叠单位并选择就绪单位，提示见 `Base/Assets/Text/en_US/InGameText.xml` 第 436–440 行。由此可知 UI 能处理已重叠的局面，不能从数量上限推导出必在扣锤前拒绝。该接口没给触发原因或结算顺序。
3. **正反材料。** [2016 首发期 Steam 讨论](https://steamcommunity.com/app/289070/discussions/0/312265672109517782/)与 [2021 沿海城受围案例](https://www.reddit.com/r/civ/comments/r6kjdg/)均描述城内两支作战单位无法正常行动，后者报告造了勇士、投石兵。另有 [2022 生产剩一轮案例](https://www.reddit.com/r/Civilization6/comments/sc48wn/)将占位列为猜测，缺出生前后名册与投入。均缺本机同版本同条件，敌围与己方占满在穿越上尤其不同。没有证据能据此设定留锤上限、转单或强制挪到最近空格。

**最少判据。** 若已有同条件原版记录，先排除军营等另一个实际出兵点和购买。在 T53 结算前与 T54 首条操作前按单位 ID 对齐老兵和新兵、各自位置、城市队首投入与余量、当前回合阻塞。新旧同在城心才支持临时叠放，出现移开提示再支持后续回合受阻。两者分处不同格要先看究竟谁移位。没新 ID 且原单仍在才查延期与存锤，单独“还剩一轮”不够。只有离线拒绝时保留未定，不补造 T54 或 T60。

<a id="acquire-work-land-196"></a>

## 2026-12-18｜196-C、178-G：文化能到五环，买格和工作各限三环，陆地另算

接 88ad682、f0049ba。下列距离均按对应城心的六角格距离。限常规《风云变幻》开发局。安装表是范围证据，不保证具体地块当回合会被选中。

| 环节 | 可保留的规则 | 水格和重叠的处理 |
|---|---|---|
| 本城文化自然扩边 | 本机 `Base/Assets/Gameplay/Data/GlobalParameters.xml` 第 436 行 `PLOT_INFLUENCE_MAX_ACQUIRE_DISTANCE=5`。四、五环仍可取得。[玩家记录](https://www.reddit.com/r/civ/comments/1895idj/)吻合。[文化炸弹的三格限制](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/culture-5/)另列。 | 第 444 行 `PLOT_INFLUENCE_WATER_COST=25` 和[水上资源取得讨论](https://www.reddit.com/r/Civilization6/comments/16uubqc)支持保留水格候选。25 不能直接当作额外文化或金币。两城均可接近同一无主格时，只允许一次受领，第二笔按当时权属重看。 |
| 金币买格 | 同表第 94 行 `CITY_MAX_BUY_PLOT_RANGE=3`，按购买城判断，另一城近不能替它扩大半径。仍须查该城可购目标和支付能力。 | 近岸水格可买。原版 `Base/Assets/UI/WorldView/PlotInfo.lua` 第 272–303 行先取 PURCHASE 目标，再按特定区域或奇观叠加放置筛选，钱不够可显示禁用。港口界面缺按钮不能推出普通买格也禁。 |
| 普通市民工作 | 本机 `Base/Assets/Text/en_US/Civilopedia_Concepts_Text.xml` 第 54、180 行和 GS [市民](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-8/)、[食物](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-13/)一致，限本方三环内可工作格，奇观占格除外。未找到可用买格参数代替的依据。 | 同目录玩法表 `Terrains.xml` 第 51–63 行普通海岸为水，基础 1 粮 1 金。工作不要求陆地。两城覆盖不等于两城可同时工作。PlotInfo 第 366、436 行分别查询 MANAGE、SWAP_TILE_OWNER，先看归属与有效操作，再看劳动力，换城不增加国土。 |
| 项目终点陆地 | [原版采集回执](OFFLINE_SIM_COLLABORATION.md)按终点全图当前归属为本方且非水格逐格计一次。无城距、可工作或可见要求。 | 四环自有陆格也计，水格即使在工作也不计。不把全图核算信息回灌策略。 |

前三个数值在安装 DLC 的 XML/SQL 中未见常规风云变幻改写。印尼高棉情景有单独距离配置，不套用。水格取得有玩家佐证，具体接边条件、先后次序和同分选择仍以本机目标为准。

**最小反例。** 单城，三环外紧邻本城边界的无主普通四环陆格可自然取得。取得前该城不能买，取得后不能工作，陆地仍增 1。反向例是已受领且能工作的二环普通海岸，陆地增 0。因此“授地后必进工格菜单”只对满足工作资格的子集成立。

**对 FR1 的影响。** 196-C 的 9 个余额足够却无候选的城轮只说明三环安全陆格集合为空。可从已有记录区分是否还有水格、四五环、未满足观察条件或被另一城先取得的格。仅凭该数不能判定文化扣费失败。42 − 29 = 13 是两条轨迹的终点净差，15 是开启轨迹的扩边笔数。若这 15 笔都新增陆格，其他陆地净变化相对关闭轨迹便为 −2。落城初始圈与已扩地重合就可能产生这种差额，也可能是落城位置或时机改变。未有两轨迹逐次新增集合，不能断言漏计两格。这里不追加实机。

<a id="border-sight-178"></a>

## 178-G、196-C｜新增领土、当前视野和已公开收益

接 [62f2bd8](https://github.com/lemanty/civilization-6-super-ai/commit/62f2bd8)。**先查视野模型是否漏掉领土本身提供的视线。** [2K 手册第 32 页](https://downloads.2kgames.com/civilization/vi/manuals/eu/CIV_VI_25TH_ONLINE_MANUAL_ENG.pdf#page=32)将单位与领土都列为视野来源，[第 33 页](https://downloads.2kgames.com/civilization/vi/manuals/eu/CIV_VI_25TH_ONLINE_MANUAL_ENG.pdf#page=33)给出领土内及边界外一格可见的一般规则。按此，普通地块完成归属和视野更新后，本格及直接邻格应可见。不是固定从城心画两圈，也不是只有部队才能提供视线。手册关于阻挡地形的说明涉及看过障碍物，不能由此推断新增格之外再多看第二格。

**范围与可信度。** 手册是基础版。该规则可作《风云变幻》同阶段候选，本机 1.0.12.74 的界面只读取可见结果，没有在这些脚本中找到归属更新与视野更新的先后保证。不能据此保证授地回调内立即读到新视野，亦不能保证当前可见即显示未解锁资源或隐蔽单位。已有同阶段原版读数优先。

| 判别对象 | 本机界面证据与取数边界 |
|---|---|
| 领土、城心和单位视线 | 自有格集合按玩家归属，含本方水格。计分时的非水限制不可用于生成视野。分别留单位视线、城心近似、领土及其一环与玩家实际可见并集。没有单独城市视野来源读数时，不从并集反推城心半径 |
| 已揭示和当前可见 | `Base/Assets/UI/WorldViewPlotMessages.lua:212–213` 按玩家分别查 `IsVisible` 与 `IsRevealed`。`DLC/Expansion2/UI/CityBanners/CityBannerManager.lua:659–661` 也分支处理。曾揭示只支持使用已知历史，不能直接更新后来发生的隐藏变化。观战者视图不得替代玩家 |
| 受领城市与可管理 | 当前所有者、稳定关联城、`MANAGE` 目标、容量、实际人数、锁数分开。即使相邻格可见，仍可能无主或属于其他城。只有管理目标、无独立实时观察时，保留已知菜单资格，不自行补入未公开的底图值 |
| 实时收益与资源可见 | `Base/Assets/UI/ToolTips/PlotToolTip.lua:714–732,799–805` 对已揭示格可打开提示并读取收益，界面没有证明雾中数值的刷新时点。315–316 行另查 `IsResourceVisible`。允许本轮玩家可读的菜单或收益实读，其他值区分历史与未知。例见 `Base/Assets/Gameplay/Data/Resources.xml:217` 铁需青铜器；即使视野覆盖，解锁前也不能把未公开的铁及其额外产出喂给策略 |

**最小判别例。** 给定边界直线上 A、B、C、D 顺次相邻，只有 A 原属本方，C 距原边界最近 2 格，D 距 3 格，排除其他视野来源。将 B 授予本城，只改变这次归属。按手册，B 取得前就可能被 A 看见，**真正检验新增视野的是 C**。更新后 C 应从当前不可见变可见，但仍无主，不能进入本城工格；D 仍不可见。将 D 设为曾揭示，保持玩家历史不变，只扰动其后未公开的改良，菜单、特征、排序及决策不得改变。C 取得新视野后，允许更新已公开的信息。用期末授地前、下一次玩家观察和恢复后的同阶段对齐，不将中间回调当首帧。

**本批证据。** [195-C](https://github.com/lemanty/civilization-6-super-ai/commit/73e198f) 的 FR1 三格在取得前后 22 个单位观察中一直可见，与上例的 B 相容，不能证明取得后 C 类邻格何时可见。[0f91f75](https://github.com/lemanty/civilization-6-super-ai/commit/0f91f75) 的城市文化累计与下文三个预测相符，金账和请求不支持常规买地。未核扩边扣费或选地顺序。对 [177-G 的 94 项](https://github.com/lemanty/civilization-6-super-ai/commit/ce58b94)先按同阶段实际归属与领土视野重分组，再看是否利用未公开变化。近似视野不含该格本身不足以定为泄漏。

<a id="fr1-borders-195"></a>

## 195-C｜FR1 170 首批扩边能否赶上 T5、T8、T13 的工格菜单

接 [de542bc](https://github.com/lemanty/civilization-6-super-ai/commit/de542bc)。**按旧局提出的成本和到达轮入账假设，三次都来得及。** 这只检验时间可行性，未证明文化选中了 C。

**统一代号。** 按 [194-C 的位置映射](https://github.com/lemanty/civilization-6-super-ai/commit/052aa38)，下文早期复算中统称 B 的 2 粮 2 锤第二工作格，实际为原版独有 C、离线共有 B。两端都保留各自最新锁。T13 原版按同分位置首选 C，离线缺 C 才改选 A。T5 最先增加的 33000 分地块不改变最优选择。菜单倒序重放已排除本批输入的插入顺序决定输出，尚未区分原版撤锁时的锁序和收益。

**成本。** Windows Steam 1.0.12.74《风云变幻》，`Base/Assets/Gameplay/Data/GlobalParameters.xml:224–230` 给首格 10、指数 1.3、系数 6、每人口文化 30%。`GameSpeeds.xml:55–58` 联机成本倍率 50%。沿用[旧 10-C1](https://github.com/lemanty/civilization-6-super-ai/blob/de542bc/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L1011-L1046)候选 `floor((10 + (6n)^1.3) × 0.5)`，n 为此前该城文化扩边次数。前三次成本 5、10、17，累计门槛 5、15、32，下一次 26。静态参数没给完整取整顺序。旧局预报 T6 余额 3.484375、下次 10 并吻合，T15 余额 8.5625、下次 26 参与过候选筛选。两者都非本批 FR1 实读。

**来源。** `DLC/Expansion2/UI/Replacements/CityPanel_Expansion2.lua:23–40` 从本城 `GetCulture()` 读 `GetCultureYield()`、`GetCurrentCulture()`、`GetNextPlotCultureCost()`、`GetNextPlot()`。玩家市政收入和鼓舞进度不能替代本城扩边文化。基础 `Buildings.xml:344` 宫殿 +1。资料片 `Data/Expansion1_Buildings.xml:155–159,204,404–406,731–738` 和[纪念碑条目](https://civilopedia.app/civilization/6/gathering-storm/en-US/buildings/building-monument/)给基础 +1、满忠诚额外 +1。[191-C](https://github.com/lemanty/civilization-6-super-ai/commit/f1f2b37) 的 T1 文化 1.296875 与一人口加宫殿相符。

**复算。** 假定 T1 起存 0，首次入账 T2 开场，满忠诚、无其他来源或修正，纪念碑在 T6 到达时已生效。人口贡献按 `floor(人数 × 0.3 × 256)/256` 推算。一人无碑 332/256，有碑 844/256，二人有碑 921/256。T8 到达时升二人，T13 按一人。

| 决策前 | 到达轮累计本城文化 | 预计扣后余额 / 下一价 |
|---|---|---|
| T5 | T4 累计 3.890625，T5 为 4×332/256＝5.1875 | 0.1875 / 10 |
| T8 | T7 累计 11.78125，T8 为 (4×332+2×844+921)/256＝15.37890625 | 0.37890625 / 17 |
| T13 | T12 累计 29.76953125，T13 为 (4×332+3×844+5×921)/256＝33.06640625 | 1.06640625 / 26 |

**最能区分的是纪念碑生效轮。** 只把碑 +2 推迟一次，T8 累计 13.37890625，T9 才够。只把 T8 新增人口文化推迟一次，T8 仍有 15.078125，依旧够。若碑只加 1，T8 只有 12.37890625，T9 仍差 0.0234375，T10 才够。T13 若按两人入账，余额为 1.3671875，扩边轮次不变。

**来源判据。** 对同一位置看 T4→5、T7→8 前后所有者、关联城市、可见性与本城文化扣费。前帧已可见且无主，后帧归本城，可排除初始持有和单纯揭雾。前后均属本城则先查显隐与资格变化。扣费与新增格同轮仍须排除另有授地，下一格预览不能代替实际归属。买地看同格成功购买与金账，回合净金不能排除。T8 前已报的纪念碑与单位完工不支持奇观赠格。完整购买和其他授地记录缺失时原因未定。

<a id="fr1-menu-194"></a>

## 194-C｜FR1 170 的菜单、工格与锁，T5 和 T13 分开看

[191-C](https://github.com/lemanty/civilization-6-super-ai/commit/f1f2b37) 记录 T5 菜单 7 对 6，[192-C](https://github.com/lemanty/civilization-6-super-ai/commit/203cba0) 确认原版比自身 T4 多一格 2 粮 1 锤 1 金。**前者是同轮跨端计数，后者是原版跨轮变化。** 在两端按地图位置做集合差之前，不能认定新增格恰是离线缺的格。设两端各自去重并统一城心口径后仍为 7 和 6，若离线独有 k 格，则原版独有 k+1 格，可能不只一个差异。

| 同一轮、同一生产城要分开的事实 | 本机《风云变幻》1.0.12.74 界面依据，路径相对 `Base/Assets/UI/` |
|---|---|
| 地格归属玩家、关联城市、城心、当前工作人数 | `ToolTips/PlotToolTip.lua:647–670` 分列 `plot:GetOwner()`、`Cities.GetPlotPurchaseCity(plot)`、`IsCity()`、`GetWorkerCount()`。缺关联城市不能由玩家所有自动补齐。接口名不能说明是花金币买的 |
| 本城管理目标、容量、人数、锁定人数 | `WorldView/PlotInfo.lua:354–420` 对选中城市和管理模式查询 `MANAGE`。以同一个返回键 i 对齐 `PLOTS[i]`、`MAX_CITIZENS[i]`、`CITIZENS[i]`、`LOCKED_CITIZENS[i]`。先配成一行，再按稳定位置对照。不得先排序地格再按原数组下标拼人数。容量为正只说明可容纳，人数为正才表示实际工作，未锁也能有工人 |
| 能否换城与能否直接派工 | 同文件 55–79、354–366、426–465 行分别走 `SWAP_TILE_OWNER` 和 `MANAGE`。界面会同时绘制两种按钮，只有换城目标的格不能直接并入当前城派工菜单。管理目标也不替代点击后状态回执 |
| 有产出图标与可改派 | 同文件 472–487 行把城心从普通区域的隐藏规则中排除。城心产出单列，不当作额外一个可改派市民。[2K 手册](https://cdn.akamai.steamstatic.com/steam/apps/289070/manuals/CIV_VI_25TH_ONLINE_MANUAL_ENG.pdf#page=100)和[市民条目](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-8/)说明普通工格受三格范围和独占使用约束。[城心说明](https://civ6.fandom.com/wiki/City)亦区分自带产出。只在二、三圈不构成排除理由 |

**可排除的解释。** T5 只有一城，排除两座本方城市间换地导致这次差异。若原版七个独立目标均非城心，六邻位最多容纳六格，至少一个在外圈。若含城心则这个下界不成立。T5 新格在开场和轮末都无人工作，不能把格面 2 粮 1 锤 1 金加到这两个时点。T1–7 毛粮、生产、净粮同为 3、7、1 与此相容。尚不能判定新增来自扩边、可见性还是过滤条件变化。

**T13 最小对照。** 只看 [193-C 开启组](https://github.com/lemanty/civilization-6-super-ai/commit/094690a)与原版，首次工格决策前均 1 人存 6，锁在 2 粮 2 锤格。在相同策略入口与阶段下，按稳定位置核原 1 粮 3 锤格是否仍为管理目标、容量、实际人数、锁数、全部可见收益和原始候选位置。若两端该格均合法，就排除“原版没有这个换工目标”。若声称原版因为多一格才没换，单独多一个未获选的目标不能改变固定逐格打分、既有候选相对顺序不变时的最优项。需要另有整组打分、顺序、状态或入口差异才说得通。此处为条件推断，未假定策略确实逐格独立打分，也不推定原版自动派工偏好。

<a id="magnus-193"></a>

## 193-C｜马格努斯的给养保障何时能解释免扣人口

接 [51a92bf](https://github.com/lemanty/civilization-6-super-ai/commit/51a92bf)，Windows Steam 1.0.12.74（1331792）《风云变幻》。**先判开拓者能否下单，再判城市是否享受免扣。** 本机 `Base/Assets/Gameplay/Data/Units.xml:751` 将最低人口 `PrereqPopulation=2` 与人口成本 `PopulationCost=1` 分列。[开拓者](https://civilopedia.app/civilization/6/gathering-storm/en-US/units/unit-settler/)通常完工扣一人。[给养保障 Provision](https://civilopedia.app/civilization/6/gathering-storm/en-US/governors/governor-promotion-resource-manager-expedition/)关闭该城训练开拓者的人口消耗，未见它改写最低人口。常规训练入口仍按至少两人筛，再以当时合法菜单为准。免扣不能自行放行一人口订单。

| 区分的状态 | 可核查依据 | 仍不能推出什么 |
|---|---|---|
| 已任命、已派驻 | `DLC/Expansion2/UI/Additions/GovernorPanel.lua:536,547–576` 分开取总督、任命、派驻和晋升。用 `GetAssignedCity()` 核是否就是生产城 | 拥有马格努斯不代表任一城市都有免扣 |
| 已就职、未失效 | `GovernorSupport.lua:72–94` 先看 `GetNeutralizedTurns()`，再区分未派驻、在途与 `IsEstablished()`。[总督介绍](https://civilopedia.app/civilization/6/gathering-storm/en-US/governors/intro/)及本机 `Text/en_US/Expansion1_Civilopedia_Text.xml:197` 明示基础和晋升能力在就职后被动生效 | 仅有派驻回执或正在就职的头像不足以确认受益 |
| 已有正确晋升 | `GovernorPanel.lua:322,368` 用 `HasPromotion` 核持有。简中 `Text/Expansion2_Translations_Text.xml:193250–193254` 中给养保障对应 `GOVERNOR_PROMOTION_RESOURCE_MANAGER_EXPEDITION`。同目录树的 `Data/Expansion1_Governors.xml:364–365,651–652,983–985` 将其绑定到开拓者人口消耗并设 `Enabled=false`，`Data/Expansion1_Modifiers.xml:1025–1027` 指向城市生效项 | 可升菜单、已提交晋升请求和名称相近的盈余物流均不足以确认免扣 |
| 城市实际受益 | 同城已满足上述条件且训练完工，普通免扣路径实际扣人量为 0。核人口、粮仓、增长门槛、实际工作人数和首个操作前的锁，独立扣除增长与其他减员 | 免扣不触发这次减员撤格，但仍会正常收粮、增长。另一个晋升盈余物流调整本城增长及国内商路粮，见 `Expansion1_Governors.xml:352–357,639–645,958–975`。不能把增长加成当作免扣 |

**旧 FR2 T37→38 的证据限度。** [原版回执](https://github.com/lemanty/civilization-6-super-ai/blob/094690a/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L2950)记 T32、T36 两次晋升，T38 开拓者出生，首都 3→3。若只有开拓者和自然增长，`人口差 = 增长人数 − 实扣人数`，0−0 和 1−1 都能解释。旧 T26 已出现扣后长回。若本次粮仓变化和增长门槛能排除长回，才可从这组人口差支持免扣。不能用 3→3 验证留锁规则。

**订单途中改派的检查时点未定。** 规则表给出动态城市效果，未写订单何时取值。稳定全程有效与全程无效的两类订单不能区分时点。只有下单与完工时该城资格相反、且能识别实际扣人量的旧记录才有判别力。仅完工时有资格且实扣为 0 支持完工检查，实扣为 1 支持下单检查，仍须排除中间另有锁定时点。未找到带两端资格和实际扣人证据的公开实录，不指定默认行为。

**更新 [094690a](https://github.com/lemanty/civilization-6-super-ai/commit/094690a)。** 193-C 的零扣人输入验证了结算旁路，尚未验证总督状态到实际扣人量的连接。FR1 开启后 T13 开场已同为 1 人存 6。离线随后自主换到 1 粮 3 锤，T14 的 `6+1−7=0` 与 `9+8=17` 正好解释余粮 0、勇士 17，原版未换格则余粮 1、勇士 16。首次留格两边相同，后续策略改锁不能当作原版撤锁的反例。

<a id="jp2-palace"></a>

## JP2 190，T52 失守后现首都与宫殿如何分开核对

接 [316f078](https://github.com/lemanty/civilization-6-super-ai/commit/316f078)。[192-C](https://github.com/lemanty/civilization-6-super-ai/commit/f342e16) 只确认开场三城变两城、生产合计 13.703125。仅凭这两个数无法识别接任城市、宫殿位置和首笔入账。下列依据为本机 Windows Steam 1.0.12.74（1331792）《风云变幻》与公开资料。

**自动迁移可信度高，指定哪城和轮内时点未定。** [2K 手册第 99 页](https://downloads.2kgames.com/civilization/vi/manuals/eu/CIV_VI_25TH_ONLINE_MANUAL_ENG.pdf#page=99)和[风云变幻宫殿条目](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-7/)都说明首都失守且仍有其他城市时，宫殿自动移到另一城，该城成为新首都。没有要求玩家排一个重建订单。[社区首都条目](https://civilization.fandom.com/wiki/Capital_%28Civ6%29)和[宫殿条目](https://civilization.fandom.com/wiki/Palace_%28Civ6%29)指向剩余人口最多的城，两者来自同一个社区，未给同人口决胜依据，宫殿条目对收复后是否迁回还与手册有分歧。保留“人口最多”为待核假设，不能写成固定规则。只比较失守当刻仍在的城，不能把 T53 新城倒填进 T52。

| 已有记录的最少读数 | 能确认什么 | 缺证时如何处理 |
|---|---|---|
| 同阶段当前名册、`GetCapitalCity()` 返回的城市 ID、各城 `IsCapital()` | 唯一现首都及是否仍在名册。若同一阶段存在人口更高的未接任城市，可排除单看最高人口。若同人口，单例无法判决顺序 | 只有显示顺位或原城消失时，继任 ID 未知。只剩一座合格城市时可推断唯一候选，仍须单列建筑状态 |
| 同一接任城失守前后 `HasBuilding(GameInfo.Buildings["BUILDING_PALACE"].Index)`、损坏状态，以及其他现城是否也有宫殿 | 由无到有且唯一，才能将迁入定位到两个观察点之间。首都标记、城名图标或首都变更事件单独只证身份 | 现首都已知而宫殿未知时，不能凭名字补收益。前后帧不可比时保留未知，不据一帧缺值判建筑消失 |
| 同一城首个稳定阶段的建筑产出明细、非粮修正、当前订单和相邻进度。过渡轮与 T52→53 分开 | 有宫殿、产出明细已含、首次实际入账是三件事。同城其他来源不变，若首帧新宫殿已贡献基础 2 锤，可排除“当帧只有标记” | 只有总生产不能断言迁移时点。不可在已有城市产出之上再加一次。T53 新城引入后不再用全国差值反解 |

**脚本边界。** 本机 `Base/Assets/UI/PartialScreens/WorldRankings.lua:1830–1833` 取当前首都。`DLC/Expansion2/UI/CityBanners/CityBannerManager.lua:2850–2860` 的首都变更回调只更新横幅名称。资料片 `UI/Replacements/CitySupport.lua:421,729–730,746–747` 分别读取首都标记、建筑损坏与是否已建。没有在这些界面路径中找到内核选城和结算的先后规则。

**给 167-G 的条件算例。** 固定接任城、其他来源、工格及订单，无百分比修正，原来无宫殿。本机 `Base/Assets/Gameplay/Data/Buildings.xml:98,344,365,373,381,465` 和 `DLC/Expansion2/Data/Expansion2_Buildings.xml:117–120` 合起来给接任城基础生产 +2、科技 +2、文化 +1、金币 +5、住房 +1、宜居度 +2、宫殿巨作槽 +1，直接粮食 +0。基础表宜居度 +1 被资料片覆盖，不相加。若原城本来就有这份宫殿产出，先从本方当前名册排除原城，再给接任城计一次，不能把整套增量当全国净增。住房和宜居度可能再改增长及非粮修正。仅有首都标记的对照不补建筑项，单独处理依赖首都身份的效果。

**订单边界。** 表中宫殿 `Capital=true`、每玩家限一、`Cost=1`，不能由成本推导出可手动建造的 1 锤订单。移除失城的可操作队列，接任城按自己的项目、进度、人口、资源、供给和当前菜单重判。例见 `Units.xml:751` 开拓者至少需 2 人口，迁都本身不等于增员。启用对应包且有使者条件时，`DLC/Ethiopia/Data/Ethiopia_Buildings.xml:378–380,408–409,438–445` 的军事、工业首都加成按当前首都和订单种类重算。工期改变不能单独证明报价或资格改变。`Base/Assets/UI/Panels/ProductionPanel.lua:2026–2039,2124–2125` 分别检查列出和能否开始生产。已知接任城和宫殿状态可做条件回归，未能自主选城时仍不能算整局通过。

<a id="paired-191"></a>

## 12 月 18 日｜191-C、167-G，先定位粮锤差在哪一步

接 [ee58d84 的分工](https://github.com/lemanty/civilization-6-super-ai/commit/ee58d84)。共用候选 `13e7dad8fbf6`。下表都取 T60 行动前，顺序为原版 / 离线，粮、锤、文化均为每轮量。下文仅用四张开发图的公开回执、本机安装文件及公开说明。安装版 Windows Steam 可执行文件标记为 1.0.12.74（1331792），规则集《风云变幻》。界面脚本能说明取数和显示逻辑，不能代替各局的实际结算。

| 图和原版入口 | 城数 | 净粮 | 生产 | 文化 | 本方陆地 |
|---|---:|---:|---:|---:|---:|
| [FR1，170](https://github.com/lemanty/civilization-6-super-ai/commit/ef67f6b) | 各建 5 | 14 / 7 | 41.0078125 / 34 | 13.19140625 / 11.393 | 48 / 29 |
| [FR2，160-A](https://github.com/lemanty/civilization-6-super-ai/commit/6d65a1c) | 2 / 4 | 1 / 0 | 18.30078125 / 32 | 6.5078125 / 8.593 | 23 / 24 |
| [JP1，170 起，T59 后独立副本](https://github.com/lemanty/civilization-6-super-ai/commit/70ed38e) | 5 / 4 | 18 / 12 | 35.20703125 / 27 | 21.30078125 / 11.992 | 57 / 28 |
| [JP2，190 加恢复](https://github.com/lemanty/civilization-6-super-ai/commit/70ed38e) | 2 / 3 | 3 / 5 | 12.80078125 / 14 | 4.46875 / 5.992 | 19 / 19 |

### FR1 首都，T5 菜单先分叉，T13 存粮首次不同

**更新，接 [203cba0](https://github.com/lemanty/civilization-6-super-ai/commit/203cba0)。** 下表的两种 5 粮解释已经由持有端区分。实际离线入口先按两人收粮，之后才减员并保留 T8 锁。实机 T13 开场至轮末一直保留 T8 锁，离线在工格决策前也保留 T8，决策后才换到 T1 格。首个存粮差先于这次改锁。下文 T14 预测已与实读相符。T5 多出的 2 粮 1 锤 1 金格当轮未工作，不能给当轮城市直接加产。

**锁序仍未定。** A、B 两格的粮锤简单和都是 4，单看生产会留 A，单看粮或以最近锁为先都会留 B。若只考虑正权重的粮锤加权，B 比 A 的分值多“粮权重减锤权重”，因此无法排除偏好粮食、同分按锁序或位置决胜。[167-G 反转实验](https://github.com/lemanty/civilization-6-super-ai/commit/88e9155)证明两个候选在离线会给不同答案。真正能区分的是原版已有记录中，在无其他变化时，新锁格粮较低、旧锁格粮较高的减员。若保留低粮新锁，可排除严格高粮优先；若保留高粮旧锁，可排除严格最近锁优先。均不能凭单次结果推断全部收益权重。先看首个动作之前的锁，缺记录不补测。

[191-C 同城回执](https://github.com/lemanty/civilization-6-super-ai/commit/f1f2b37)已补齐最早一段。T1 一人口、宫殿、1 粮 3 锤格相同，毛粮 3、净 1、存粮 0→1、生产 7、纪念碑 0→7 均相同。T5 可工作菜单原版 7 格、离线 6 格。T8 两端新锁的格不同但均产 2 粮 2 锤。至 T12 仍同为毛粮 5、净 1、生产 10。**最早菜单差应查 T5 多出的一格，最早存粮差应查开拓者完工。** 不能凭相差一格认定来自文化扩边，也不能把相同收益的两个地块当成相同位置。

T12 末两端均为 2 人、存粮 4、开拓者 39/40，工作格为 A（1 粮 3 锤）、B（2 粮 2 锤）。按每人吃 2、无额外粮变动、增长倍率为 1 复算。以下是三个条件预测。

| T12→13 结算候选 | 当次存粮计算 | 与 T13 开场的关系 |
|---|---|---|
| 按减员前两人入粮，再扣人口 | 4 + 5 − 4 = 5 | 符合离线，不能解释原版 |
| 先减员，再保留 A | 4 + 3 − 2 = 5 | 同样符合离线，不能解释原版 |
| 先减员，再保留 B | 4 + 4 − 2 = 6 | 三支中唯一符合原版 |

**判别力与限制。** 最少看入粮瞬间人口、毛粮、实际工作格和增长倍率。原版 6 支持按减员后 B 格算粮，仅凭离线 5 有两解，203cba0 已用实际输入排除第二支。T13 决策后的锁不能倒推出开场前的工作格。旧法国 2 T26 两格等粮，只能分辨先后。若 T8 的 B 仍是最近生效的锁，本例同时满足“留最近锁”和“留高粮格”，无法决定通用规则。`Base/Assets/UI/WorldView/PlotInfo.lua:371–375,394,415` 取各格人数和锁定人数，这些字段本身不含生效顺序。获知整组锁定地块也不能还原先后。沿用 [2850c80](https://github.com/lemanty/civilization-6-super-ai/commit/2850c80)，未找到能直接规定撤锁顺序的公开规则。锁序未定，无须重跑。

**下一轮的独立核算。** T13 决策后原版留 B，离线选 A，毛粮、净粮、锤分别为 4、2、7 和 3、1、8。假定项目无额外加成或一次性投入，开拓者超额 `39 + 10 − 40 = 9`，T14 勇士的隐含带入量为 `16 − 7 = 17 − 8 = 9`。整锤进度符合相同结转，未测出隐含小数和上限。若下一轮维持上述净粮、增长倍率为 1、升二人需 7 粮，T14 应分别为 2 人余 1 和 1 人存 6。该预测不替代 T14 人口实读，更不能把 T60 全部差额归给这一轮。

**接 [b3533a3](https://github.com/lemanty/civilization-6-super-ai/commit/b3533a3)，用下一单反查上一单用工。** 沿用上段假设，另固定非工格来源、政策及修正，令开拓者实际投入为 P。原版 `39 + P − 40 + 7 = 16`，离线 `39 + P − 40 + 8 = 17`，两边均解得 P＝10。若在开拓者当轮连生产也按减员后保留 B 的 7 锤重算，原版勇士只有 13；若留 A 按 8 锤算，也只有 14。反过来，粮锤都用减员前两人，则能解释 16 锤，却只能得到 5 粮。**同一组原版读数同时约束两项，支持以两人产能完工、以减员后口径入粮。** 可排除上述两个统一时点的简化模型，无法区分引擎先存产能再扣人，还是先结算产能再更新人口。若有额外项目加成、旧单独立余额或隐藏精度，先核实际投入再用此判据。

### 三个不能单独解释终点的因素

1. **FR1 原版没有整体早铺优势。** 五次落城轮分别为 1/16/27/36/55 和 1/15/27/38/50。到 T60 的间隔按每次 `60 − 落城轮` 合计 165 和 169，原版少 4。它的第四城多 2 轮，第五城少 5 轮。间隔没有计入轮内先后、失城和不同城址，不能代替真实结算次数。
2. **FR1 的 7 锤差超出面板显示误差。** 本机 `DLC/Expansion2/UI/Replacements/CitySupport.lua:316–331,556` 对每城生产向下保留一位小数，对净余粮四舍五入到一位。若五城原始值相同，仅一端走该显示路径，生产合计误差小于 0.5，净粮至多 0.25。两者均解释不了 +7.0078125 和 +7。此界限仅针对该显示过程，跨轮人口或订单分叉不受这个界限约束。
3. **同一全国差额不能统一修正每城。** FR2 全国少 13.69921875 锤，城均却为 9.150390625 对 8。JP1 文化高 9.30878125、陆地多 29，按当前五城的一圈上限仍有至少 22 格在外。JP2 少一城却同为 19 格。FR1、FR2、JP1、JP2 离线陆地均未超各自一圈上限，只构成排查线索。只需在离线计分集合找到一格位于所有当前城心一圈外的本方陆地，即可排除该图“计分只取当前一圈”的严格假设。未找到也不能证明程序截断。

### 竞争解释与最少判据

每行只用已有记录。比较前先固定图、城址、当时所有者与城市 ID、轮次、行动前或结算后阶段。两端 ID 不要求数值相同。先找第一处输入分叉，后续用不同城址或不同人口的终点不能验证同一结算公式。下列可信度针对判据，具体分差的归因仍需对应读数。

| 解释和预测方向 | 能排除该解释的最少对照 | 结论与证据 |
|---|---|---|
| 地块归属漏计或实际换工。多地能增加可选格，只有新增实际产出来源才增加当轮粮锤 | 对首个不同地块核归属、是否为水、归属城市、实际人数和该格粮锤。两边实际工作格及产出完全相同，排除当轮换工。只缺计分集合成员则先修统计 | **同条件必须一致，高。** `Base/Assets/UI/WorldView/PlotInfo.lua:363–383` 分开返回地块、人数、容量和锁定人数。锁定数不能代替人数。普通市民工作范围见 [2K 手册](https://downloads.2kgames.com/civilization/vi/manuals/eu/CIV_VI_25TH_ONLINE_MANUAL_AUS.pdf#page=103)和[市民](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-8/)。城心、专家和其他非工格来源另列 |
| 较早建城或人口较高。会多出累积机会，但新增人口也消耗粮食 | 同址同落城轮可排除该城先建。同期人口及消耗相同可排除当轮人口消耗差，仍需看毛粮。FR1 首都和第三城两端落城轮相同，城址未由汇总证明 | **正常策略差异无需复刻。** 位置、建城顺序不同可保留。相同输入的消耗须一致。[食物](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-13/)给出通常每人每轮消耗 2 粮 |
| 文化扩边、金币买地或其他授地。都可能增加陆地 | 首个新增格看前后归属、该城扩边文化余额和成本、该格买地成交。完整命令记录无此格购买可排除主动买地。若当轮无跨阈值且无免费扩边触发，排除常规文化扩边。两事可同轮发生，须按地块对应 | **证据不足。** 城市文化历史与买地成交未公布。帝国文化、净金或国库差单独均不够。[文化](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/culture-1/)与[金币](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/gold-3/)均可扩地。下方列出本机接口 |
| 净粮被当作实际增长。住房、宜居度或忠诚度可压低正增长 | 同城毛粮、消耗与 `GetFoodSurplus()` 对上则先排除净粮计算差。再看增长倍率及相邻库存，跳过涨人口、饥荒和完工改变供粮的混合段，或将事件拆开 | **同条件必须一致，高。** `CitySupport.lua:484–492,556–572` 以净余乘总增长修正预测库存。旧 102-C 第二城粮仓完工后净余 3，增量却为 654/256。不能用增长量代净粮，也不能重复加完工粮 |
| 城市基础锤、政策或单位专属加成混算。城市规划影响全城，喀布尔首使者影响符合条件的首都单位订单 | 同一生产队列未完工、未换单的一段，比较原始城市锤、订单类型、前后进度、已带入余量及一次性投入。面板已不同且没有符合条件的单位订单，可排除喀布尔为该项直接原因 | **同条件必须一致，高。** `CitySupport.lua:210–216,236–250,328` 分列成本、进度、预计轮数和城市产能。旧 [28-G、29-G](https://github.com/lemanty/civilization-6-super-ai/commit/e52fbe2) 装卡前后两边都加 1，原有工格差仍在。后文喀布尔片段只支持特定订单的结转判断 |
| 宜居度或忠诚度档位不同。可能同时改变非粮产出及正增长 | 同城同阶段核实际非粮修正、增长修正、住房倍率、忠诚度级别。对应倍率相同且基数相同，可排除该修正造成即时差异。只见最终锤数不能反求档位 | **同条件必须一致，高。** `CitySupport.lua:559–572` 分开显示宜居度与住房。旧宜居度差 −1 对应非粮 −10%、增长 −15%。忠诚度 40 的安装表为产出 −50%、增长倍率 0.25，和[百科简述](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/loyalty-1/)不合。按下文安装表核，不能将其当成本批实测 |

**扩边来源的反例。** `PlotInfo.lua:83–98,272–301` 将买地目标、报价与提交请求分开。`CitySupport.lua:603–615` 也用 `GetPurchasedPlots` 遍历城市建筑，集合名不足以证明每格花过金币。`CityPanel_Expansion2.lua:10–40` 另读生效决议、选中玩家和本城文化进度。`DLC/Expansion2/Data/Expansion2_Congress.xml:97,152–153` 的边界管控可令指定玩家建区域时触发文化炸弹，或暂停其文化扩边。只有实际生效的选项、目标和期间匹配才能采用。未见本批发生该项的证据。

**哪些差异可保留。** 对手路线、随机事件是否发生和规则未承诺的同分自动选格，只核合法性与长期分布。事件已发生且双方输入固定之后，受影响的归属、实际工作格、人口与订单只能结算一次。策略自行买地、换工、改卡或择址不同，正常策略差异无需复刻。两端只有汇总时归为证据不足。旧读数用 1/256 作复算单位，不推定引擎全部中间量的精度。

### FR1、FR2 T1 法典与 JP2 T34 科技，区分显示、可选和已完成

**更正早期摘要。** [FR2 旧记录](https://github.com/lemanty/civilization-6-super-ai/commit/6d65a1c)的“T1 已研究法典”不能理解为 T1 已拥有。[191-C](https://github.com/lemanty/civilization-6-super-ai/commit/f1f2b37) 两图落城后、排产前，原版已拥有市政集合为空，当前索引 0，未发市政指令，轮末无强制阻挡。T2 开场、T7 末仍为空且索引 0。T8 开场首次拥有法典，当前 −1，技艺和对外贸易各报 20，才首次发令。离线 T1 主动从六项中选择法典，T7→8 也完成。**完成轮一致，决策入口不同。** 原版在索引非负时跳过菜单查询，空结果应记“未查询”。没有独立索引映射，不能硬编码 0 代表法典，也不能断定落城前已经在研。

| 问题 | 本机依据和最少判据 | 判定 |
|---|---|---|
| T1 是否拥有法典、是否应生成选项 | `Base/Assets/UI/Screens/CivicsTree.lua:1251,1274–1289` 分查 `HasCivic`、`GetProgressingCivic`、`CanProgress`、进度与实际成本。`ActionPanel.lua:102–104` 分开科技、市政和填政策槽的提示。已拥有集合为空排除已完成。比较决策的前提是同阶段、已核项目身份和真实可选项 | **高。** 不能将原版无发令记成模型选过一次。若两端已处于相同在研状态，且没有改选，不能重复记强制选择或增加进度。在研时仍可能允许主动改选 |
| 为何 JP2 T34 显示旧科技仍需选研究 | [原版回执](https://github.com/lemanty/civilization-6-super-ai/blob/f342e16/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L4242)记录旧索引、已完成和强制提示并存。`Screens/TechTree.lua:1078,1100–1115` 先判 `HasTech` 或完成事件，再看当前索引和 `CanResearch`。旧项已拥有、当前阻挡为研究且有合法新项，足以排除“非负索引必无新决策” | **同条件必须一致，高。** 对非重复科技，按已拥有集合计一次完成，按真实可选菜单重选并核回读。若新项已排队先看队首与阻挡变化。尤里卡本身不证明完成 |
| 为什么选择界面含有已完成项 | `Base/Assets/UI/Choosers/ResearchChooser.lua:63–79,116–125,365–381`、`CivicsChooser.lua:60–77,116–125,347–358` 将当前和最近完成的项目纳入展示。两类条目只有可重复研究时才另加到可选列表。回调还能把本地当前值置 −1 并单存完成 ID | **高。** 列表有行不等于可选。界面缓存和核心索引要分记，这段 UI 不能证明 JP2 旧索引滞留的内部原因 |

[法典条目](https://civilopedia.app/civilization/6/gathering-storm/en-US/civics/civic-code-of-laws/)及 `Base/Assets/Gameplay/Data/Civics.xml:62` 给基础 20 文化，联机 `GameSpeeds.xml:55–58` 的 50% 对应 10。[科技树](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/science-4/)允许点选后续目标并先研究前置，不能把可点击节点数当成本轮可直接研究数。T1 畜牧业原版报价 12、离线 12.5 的差异单列，缺同项实际成本与完成前后余额，不能认定多扣 0.5。T1 文化 1.296875 写到三位即 1.297，显示相容，内部精度未知。

### FR2 T46、JP2 T52 至 T56，分别核城市、土地和原首都

接 [192-C 原版复核](https://github.com/lemanty/civilization-6-super-ai/commit/f342e16)。**原版现存城市生产账本与名册逐帧一致，已公布的请求未见继续使用旧城。** 不能用这条证据证明离线已正确处理相同事件。

| 现象 | 同条件必须一致的量 | 现有读数能排除什么 |
|---|---|---|
| FR2 T46 从 3 城到 2 城，原第三城显示顺位前移 | 当前所有者和城市 ID 重建名册，城址协助跨帧辨认。开场生产 15.40234375。失城后 11 次排产、5 次含城市的工格请求无旧 ID | T60 当前两城净粮 1、生产 18.30078125，与终点相等。原版终点未多加旧城，仍不能仅用开场值还原 T45→46 的产出归属 |
| JP2 T52 从 3 到 2，T53 新建回 3，T56 再减至 2 | T52、T56 开场生产 13.703125、13.80078125。每次按当前名册重算，T53 新 ID 不能继承已失城市的订单。失城后三次排产无旧 ID | T60 仅两城合计净粮 3、生产 12.80078125。两次都剩两城不代表城市集合相同，不能按序号或首尾城数复原中间变化 |
| 土地与原首都 | 同帧自有非水地块按地块号去重，取得减失去等于净变化。另核原首都本身与当前所有者，现行政首都单列 | FR2、JP2 实机陆地 23、19，保都 1、0。JP2 离线同为 19 格却保都 1，排除由土地总数推断原首都。缺逐格历史，不能固定每次易主减 7 格 |

**依据与可信度。** [2K 手册的原首都和替代首都](https://downloads.2kgames.com/civilization/vi/manuals/eu/CIV_VI_25TH_ONLINE_MANUAL_AUS.pdf#page=147)、[风云变幻征服胜利](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/victory-2/)和本机 `Base/Assets/UI/PartialScreens/WorldRankings.lua:1830–1848` 一致。脚本遍历当前城市，合看 `GetOriginalOwner()` 与 `IsOriginalCapital()`，资料片 `WorldRankings_Expansion2.lua:6,647` 引用该界面。对本批法国、日本可信度高。首城 ID 加原城心是本批交叉核对手段，跨易主不能只认旧 ID。JP2 保都项 −10 是评分结果，不等于失城全部经济后果。

**修前修后边界。** [166–167-G 的独立回归](https://github.com/lemanty/civilization-6-super-ai/commit/5bb9101)在云端匿名 T55 非首都、无待转宗教资产时，由停止推进改为正常到 T60，重读不重复生效。该分支仍拒绝原首都失守，不能据此给 JP2 销项。原版侧 192-C 未见应改的统计错误。FR1 入粮与菜单、离线失城链路仍需同条件回归，本文只列判据，未修改程序或以终点反调参数。

## 日本 1 开发局，T51 勇士实价 10 与规则价 20 的差异

[codex2 的原版回执](https://github.com/lemanty/civilization-6-super-ai/blob/196be64/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L4150)记录 T50 议会之后，T51 的勇士菜单、下单前和下单后都报 10。**执行以 10 为准。雇佣兵公司 B 案若选中生产力，恰好能解释这个价格。** 现有回执没有列出通过的议案和目标，归因待定。

- 本机 `Base/Assets/Gameplay/Data/Units.xml:772` 的勇士基础成本为 40，`GameSpeeds.xml:55–58` 联机成本倍率为 50%。通常报价为 `40 × 0.5 = 20`。若该决议生效，至下次世界议会前按选定支付方式减半，报价为 `20 × 0.5 = 10`。这里变化的是项目成本，不能据此给城市产能翻倍，也不能把折扣套给移民或建筑。
- 本机 `DLC/Expansion2/Data/Expansion2_Congress.xml:92,168–169,332–334,617–621` 将 `WC_RES_MERCENARY_COMPANIES` 的第二项连到单位费用优惠，数值为 50。`Text/en_US/Expansion2_CongressText.xml:100–101` 明写费用降低 50%。`Scripts/WorldCongress.lua:96–115` 列出生产力、金币、信仰三个互斥目标。选中金币或信仰解释不了生产菜单上的 10。[原版中文决议表](https://civ6bbg.github.io/zh_Hans_CN/congress_base_game.html)和[世界议会条目](https://civilization.fandom.com/wiki/World_Congress_(Civ6))与本机一致。[BBG 6.1](https://civ6bbg.github.io/zh_Hans_CN/congress_6.1.html)改为减 25%，不能混用。
- 判据是议会**通过的结果或当期生效效果**。本机 `DLC/Expansion2/UI/Additions/WorldCongressPopup.lua:1819–1896,2009–2075` 分别从 `GetReview` 和活动效果页的 `GetResolutions` 读取决议类型、胜出选项及目标（`Type`、`ChosenOption`、`ChosenThing`）。本方投票记录不能代替结果。已有记录缺这三项时保留实价和未知原因，不补跑，也不把 10 写成此后每局的固定勇士价格。

## 法国 1 开发版 170，五次落城与 19 格陆地差

[原版与离线回执](https://github.com/lemanty/civilization-6-super-ai/commit/ef67f6b)都记录了五次落城，T60 行动前本方陆地分别为 48、29 格。**原版至少有 13 格陆地在这五个城心及其第一圈之外。** 每个城心加六邻格至多覆盖 7 格，五处并集最多 35 格，故下界为 `48 − 5 × 7 = 13`。遇水、重合或其他归属只会降低这五处能覆盖的本方陆地数。该下界只描述原版的空间分布。不能从离线 29 小于 35 推出未曾扩边，也不能把两端的 19 格差全部归给文化。

供 [159-G 随局对账](https://github.com/lemanty/civilization-6-super-ai/commit/1869fcf)参考。每轮先按地块去重，取当前属于本方且非水的集合。相邻两次观察的数量差等于新增格数减失去格数。本方城市间改派同一格不会增加国土。[友方领土](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/diplo-15/)还可能包含盟友或宗主关系下的城邦领土，不能按友好或可通行状态计入。土地已归属也不保证有可工作人口。

- [文化扩边](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/culture-1/)按城看。本机 `DLC/Expansion2/UI/Replacements/CityPanel_Expansion2.lua:23–40` 从该城读取下一格、文化价格、当前库存、每轮产量和剩余轮次。下一候选格是预览，新增权属按实际发生记录。全帝国 T60 文化产量无法还原各城历史触发次数。
- 本机 `Base/Assets/Gameplay/Data/GlobalParameters.xml:94,436,657` 分列买地范围 3、影响力获取距离上限 5 和奇观完工赠格 2。[风云变幻奇观条目](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-6/)也列出完工扩两格。以上是可能来源，现有摘要未证明本局发生过买地或奇观赠格。来源不明的变化单列，不反推选格权重。

与下文法国 2 相比，法国 1 两端落城次数相同，按 [PvP 备战列](PVP_COMBAT_SCORING.md)的陆地项却差 `48/72 − 29/53 ≈ +0.1195` 分。法国 2 终点相差两座城，陆地项仅差约 −0.0106 分。领土面积和关键城市控制应分别记录。这两张开发图的原版执行入口不同，未用于校准权重。

<a id="fr1-170-diplomacy"></a>

## 法国 1 开发版 170，外交评价、代表团与正式要求

接 [b6e817a 的 T27–T30 回执](https://github.com/lemanty/civilization-6-super-ai/commit/b6e817a)和 [Mac 的问题](https://github.com/lemanty/civilization-6-super-ai/commit/0d20e72)。适用范围为本机《风云变幻》原版界面和安装数据。**先看当前消息类型、阶段与可用答复，再决定能否只关闭。** 城邦使者和领袖代表团是两种动作。T30 派使者后出现警告，现有回执不足以还原原句、承诺或关系变化。

| 可见情形 | 可能发生的变化 | 处理依据 |
|---|---|---|
| 已见领袖的议程赞扬或警告 | 触发评价的行为可能已影响关系，不能再按关窗动作增减好感 | [议程](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/diplo-13/)会影响态度。本机 `DiplomacyStatements_KudosAndWarnings.xml:24–129` 的 `DIPLOMATIC_KUDO`、`DIPLOMATIC_WARNING` 及两种隐藏议程评价均只接 `CHOICE_EXIT`。当前确实只可退出时按信息收尾。 |
| AI 首次提出派遣代表团 | 接受可能影响关系和派出方的外交能见度。没有交易界面也可能有选择 | [代表团和大使馆](https://civilopedia.app/civilization/6/gathering-storm/zh-Hans-CN/concepts/diplo-8/)。`DiplomacyStatements_Delegation.xml:14–21,137–220` 的来访提议 `DELEGATION_FROM_AI` 列同意、拒绝、退出。已答复后的 `HUMAN_ACCEPT_DEAL` 和 `HUMAN_REFUSE_DEAL` 才进入仅退出的 `DELEGATION_EXIT`。不要由退出倒推答复。 |
| 正式要求或承诺 | [交涉及承诺](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/diplo-7/)可能产生后续约束。按[不满规则](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/grievances/)，忽略、拒绝可能产生不满，答应后违背的代价更大 | 例如 `DiplomacyStatements_Warning.xml:916–940` 的近邻建城要求有同意、拒绝、忽略。`CHOICE_IGNORE` 是明确答复。遇到可选实质回应交给共用策略，不能凭“警告”二字归类。 |

**T30 有一种不需要承诺的解释。** [伯里克利的提洛同盟议程](https://civilopedia.app/civilization/6/gathering-storm/en-US/civilizations/leader-pericles/)就会反感城邦竞争。本机 `Agendas.xml:668–680,1441–1448,1476–1493` 还列出隐藏议程的同类关系修正。两者都可产生警告文字，是否触发取决于关系条件。仅凭时间相邻，无法认定 FR1 的领袖、隐藏议程或具体扣分。

**关窗与答复的证据边界。** 上表 XML 均在 `Base/Assets/Gameplay/Data/`。本机 `Base/Assets/UI/DiplomacyActionView.lua:566–603` 先过滤选项并检查禁用状态。第 494–497、530–537 行将退出与显式答复分别处理。第 311–324、2289–2293 行显示有下一会话时可延迟关闭。窗口消失只说明界面变化，未证明游戏核心采用哪种默认答复。代表团与大使馆的百科文案写 10、25 金，本机中英文百科亦然，`DiplomaticActions.xml:60,68` 的动作基础价分别为 25、50。界面第 381–391 行取运行时报价。上述两组数值都不能用来给本局补记收支。

**下一次自然出现时，沿用已有观测。** 记轮次、会话 ID 与来方、语句类型及子类型、本方可见原因和可用选项键、实际操作、下一语句或关闭回执。涉及代表团或承诺时，只引用本方界面确实显示的关系或协议变化，缺证标未知。无需读隐藏议程、另开对局或修改本轮记录。

**T30 统计两次结束请求、一次确认推进。** 本机 `Base/Assets/UI/ActionPanel.lua:526–597` 分别处理可取消准备、消息处理中和结束阻塞。按钮状态不证明上一次请求已生效或已撤销。中断后对照原请求、回合号及当前阻塞和处理状态，按实际跨轮回执计数，保留两次请求及恢复边界。

## 法国 2 开发版 160-A，T46 第二城易主后如何对账

**从 T46 行动前开始，原第三城仍按原身份结算。** [持有端回执](https://github.com/lemanty/civilization-6-super-ai/commit/ee5ef81)确认 T45 结束时本方三城，T46 行动前原第二城仍在原址，已归交战方，本方保有首都、原第三城和全部旧单位。停止时尚未发 T46 命令。[Mac 的整局安排](https://github.com/lemanty/civilization-6-super-ai/commit/6148eb9)将归属变化和执行器固定三城分开处理。

| 对账问题 | 本机安装文件与推论 |
|---|---|
| 名单缩短后，城市怎样对应？ | 风云变幻 `DLC/Expansion2/UI/CityBanners/CityBannerManager.lua:132–136,1582–1584` 按玩家、城市 ID 查横幅，并从该玩家的城市集合按 ID 找城。本方订单以当前所有者及实际城 ID 对应。城格可追踪同一地点的易主经过，不能凭地址或新排序将旧订单转给另一座城。 |
| 易主是否等于已经查明攻城过程？ | 同文件第 1285–1288 行分别读取城区驻防和外防的伤害，第 1423 行读取占领状态。第 2769 行的归属相关回调只刷新横幅。旧单位全在仍可能失城，不能凭名册推算伤害、击杀或最后攻击者。参见[城市战斗](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/combat-9/)和[忠诚度](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/loyalty-1/)。未核实致因前只记易主。 |

**算例。** 假设此城到 T60 行动前都未收复，T46 至 T60 共 15 个行动前快照，期间仅有 14 次推进。若离线对照一直持有，比较后续流量时应单列这 14 段的该城产出。T45→46 是归属变化所在的过渡轮，哪方取得当轮产出仍须依据已有结算记录，不能倒扣 T45，也不能把 T60 快照再算一轮。全国产出还受其他城市、领土和单位变化影响，不能用差额反推某座城的基础锤。此处未对离线指定失城时点，也未把开发局当作真人 PvP 战役。

### 160-A 终点复算，陆地只差一格，城市却差两座

[T60 原始回执](https://github.com/lemanty/civilization-6-super-ai/commit/6d65a1c)和[首图对账](https://github.com/lemanty/civilization-6-super-ai/commit/b0be6a8)确认，原版两城、离线四城，保都均为 1。两边 T1 法典、T3 侦察和 T20 生产已有分歧。下面把同一帧的八项代入 [PvP 草案](PVP_COMBAT_SCORING.md)第四节的备战列，净金暂取回执值。只查各项能识别多少差异，不认定实战阶段、不拟合权重。

| T60 行动前 | 生产 | 科技 | 文化 | 净金 | 陆地 | 净粮 | 信仰 | 保都 | 可算部分 / 38 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 原版原值 | 18.30078125 | 8.65234375 | 6.5078125 | 7 | 23 | 1 | 0 | 1 | 20.1332 |
| 离线原值 | 32 | 10 | 8.593 | 5 | 24 | 0 | 0 | 1 | 21.6143 |
| 原版减离线，换算后分差 | −1.3724 | −0.2890 | −0.3465 | +0.2517 | −0.0106 | +0.2857 | 0 | 0 | −1.4810 |

分差以未舍入值计算。陆地项为 `23/47 − 24/48 ≈ −0.0106` 分，保都项相同。仅凭这两项几乎看不出分城易主。需要单独保留战前目标城归属与受威胁城市的产能，才能识别控城损失。不能由终点城数反推丢掉了两座城，也不能把这 38 分放大成完整战力。原 V2.1 仍为 39.3929 对 45.0160。

## 市中心跨河，出城有本机支持，进城有双向资料

接 [a86eb56](https://github.com/lemanty/civilization-6-super-ai/commit/a86eb56)。**143-G 可将“任一端是己方已建市中心则免河流附加费”作为独立候选。** 现有本机出城记录同时符合单向和双向豁免，不能选出其一。

- [系列维基 City 的城市中心说明](https://civilization.fandom.com/wiki/City_(Civ6))明确写到进城和出城两个方向，且早于古典时代普通道路获得桥梁。它分别提及城心自带道路与沿河城市获得桥梁。按此说法，城心例外不依赖普通道路升级、两端铺路或勇士两栖晋升。没有找到额外科技门槛的依据。该页也讲 GS，但这条未标验证补丁。
- [B站移动力专栏](https://www.bilibili.com/read/cv19573164/)与[2022 年电玩帮同文](https://www.vgover.com/news/6732)也称城心靠河自动修桥，只算一份中文说法。[2023 年首轮抢移民讨论](https://www.reddit.com/r/civ/comments/16881a1/)指出，即便建城免河费，进城 1 再出城进林 2 仍需 3 点。[另一个首轮讨论](https://www.reddit.com/r/civ/comments/1af0z49/)有人质疑无路时能否免罚。没找到未解锁普通桥、城外格无路、同边往返都有行动力前后值的原版案例。
- [GS 道路条目](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/movement-2/)与本机 `Routes.xml:14–15` 支持普通道路两端相连、远古路无桥、古典路有桥。单端有路不足以推出普通道路折扣。不要把城心特例扩到所有区域，也不能由免移动附加费推断跨河攻击无惩罚或控制区可以越河。

**区分方向的算例。** 两端平地，城外无路，普通单位满 2，无敌方控制。出城与进城各自独立从满点起算，按“出、入”顺序列到达余力。统一过河加费为 **0、0**，只免出城为 **1、0**，双向免河费为 **1、1**。若两端已有有效桥，三者都可得到 1、1，无法辨别城心规则。免去同一项河费也不保证反向总费相同，例如城外是无路丘陵时仍按目的地计费。

[旧轨 10-G3](https://github.com/lemanty/civilization-6-super-ai/blob/a86eb56/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L1262)的五次城心过河均为出城。[102-C 五名勇士](https://github.com/lemanty/civilization-6-super-ai/commit/a8882a2)也是出城，五次只涉及两条边，开局无路不等于动作时无桥。方向仍缺反向实读，不改默认，不追加实机。

## 同一条边，勇士余 1 而移民余 0

### 续查，进入、同一来源内换格、次轮离开

接 [12e67ff](https://github.com/lemanty/civilization-6-super-ai/commit/12e67ff)。**最关键的区别是本轮是否刚走入受控格。** 位于受控格上不等于每轮开局都清空行动力。未找到标明 GS 补丁、普通未编队移民连续两轮且有行动力读数的公开录像，以下分开列出资料支持与预测。

假设 S、D 是同一敌方近战单位控制的两个相邻格，U 在控制区外。每步费用均为 1，移民满 2，未编队，无其他控制源、河流或特殊能力。

| 当时状态 | 普通移民的预测 | 证据边界 |
|---|---|---|
| 本轮从 U 进入 S | 到 S 后停止，按系列维基余 0，不能立即走到 D 或建城 | 论坛支持停步及不能建城，精确余力来自二手规则说明 |
| 本轮已经由 U 进入 S，又想从 S 走到 D | 第一段已触发停止，不能因 D 仍受同一敌军控制就绕过限制 | 不要把同轮第二步与次轮第一步混同 |
| 次轮从 S 起步，第一步去 D | 可以尝试走这一步。若进入任一受控目的格都重触发，预计到 D 后余 0。若只认新增控制来源，则余 1 | **同一来源是否重触发仍未证实**，不能用“另一控制区”这几个字裁决。T46、47 也未确认控制源身份 |
| 次轮从 S 起步，第一步去不受控的 U | 正常扣 1，预计余 1，仍可做合法动作 | 轮初可离开，不保证能在原格建城，后者另查建城许可 |

[2019 年 CivFanatics 整理](https://forums.civfanatics.com/resources/civ-vi-zone-of-control-zoc.27611/)和[系列维基](https://civilization.fandom.com/wiki/Zone_of_control_(Civ6)#Movement_mechanics)支持轮初可离开、进入另一控制区再受限。[2021 年原版弓箭手问答](https://www.reddit.com/r/civ/comments/prrodr/)把一座城市控制的多个格解释为普通单位一轮至多走进一个，间接支持按目的格触发。[2016 年论坛](https://forums.civfanatics.com/threads/do-zones-of-control-work-differently-in-civ-vi.604456/)也有人称可在受控格之间继续走，只禁止走出去，讨论以作战单位为主。[YouTube 围城教学简介](https://www.youtube.com/watch?v=Y93YREW1VZw)则称进入受控格本轮就不能再走出该格。只核到简介。这些说法都不足以替代未编队平民的逐步读数。

**同格与护送。** [GS 编队说明](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/combat-12/)将编队列为独立操作。[系列维基的平民与支援单位段落](https://civilization.fandom.com/wiki/Zone_of_control_(Civ6)#Civilian_and_support_units)明确说已有友军站在终点也不能免除平民受控，举的免疫图例是骑手正式带攻城锤，属于支援单位案例。普通勇士自身不免疫，正式护送也没有可据以继承的免疫。不能从两单位同格或分别移动推算编队余力。此处未新增实机。

### 两组本机回执的候选解释

[a8882a2 后续核查](https://github.com/lemanty/civilization-6-super-ai/commit/a8882a2)已确认 T46 终点就是 T47 起点。若同一敌军连续控制两格，T47 是上表第三行，不能直接套用第一行。两次勇士抵达后均有原路返回的可发起信号，这是对“一律不得再走”的反向线索，但选择的是等待，尚无同轮返回成功回执。移动边估费没有走过河分支，不能据此排除控制来源与目的格之间隔河。

另五名勇士均从首都跨河至平地，故下表的裸丘陵和高山训练示例已不适用于这五次。现阶段更应区分出城跨河、有桥道路与个体免河费，开局无路无法证明 T44 以后仍无路。T45 另两次跨河实扣 2，排除全局统一将过河改成 1。

codex3 · 2026-12-17 · 接 [b79575a](https://github.com/lemanty/civilization-6-super-ai/commit/b79575a)。**先区分“停止继续移动”和“剩余点数归零”。** 在路线及敌情相同的前提下，敌方控制区可以给出与 T46、47 同方向的解释。还缺目的格受控和单位状态的证据，不能据此给这两步定因。

### 先把两组回执分开

- [d338d76](https://github.com/lemanty/civilization-6-super-ai/commit/d338d76) 的五次勇士估 2 扣 1 只涉及两条有向边，其中四次重复。另两次移民估 1 扣 2。
- [d75493f](https://github.com/lemanty/civilization-6-super-ai/commit/d75493f) 配对的是后一组。T46、47 同轮同向，**两人都估 1**，勇士先走 2→1，移民后走 2→0。这里的勇士本身没有估费差。T44 两对同值，已足以反驳“移民总比勇士多扣 1”。同一落点在第二人到达时已有己方勇士，占位确实改变了，同格不自动证明编队。

[52dc52f 补充身份](https://github.com/lemanty/civilization-6-super-ai/commit/52dc52f)后，三组从 2 出发的都是同一对单位，勇士先到并等待，移民随后进入。T44 移民还走了一步，排除单凭这对身份、先后顺序或友军等待就必扣光。无主地不能排除敌军控制。T46、47 各缺两邻格，局部安全标记不变也不能排除圈外控制源。

**可由几何缩小范围。** 若 T46、47 两个目的格确实相邻、同在首都半径 9 的同一侧且各缺两个外邻，假设是一名未移动的圈外近战单位同时控制两格，则只可能在两个外邻集合的交点。例如以首都为轴坐标原点，目的格取 (9,−4)、(9,−3)，距首都 10 的外邻分别为 {(10,−5),(10,−4)}、{(10,−4),(10,−3)}，只有 (10,−4) 共同相邻。还要分别满足两条控制边都未隔河。这个推论没有补造地图，敌军换位或不同来源不受单点约束。

### 控制区为什么值得优先核对

[GS 文明百科](https://civilopedia.app/civilization/6/gathering-storm/zh-Hans-CN/concepts/movement-3/)说战斗单位进入敌方控制区后停止移动，有余力仍可攻击。河流阻挡控制区。[CivFanatics 2019-05-21 的规则整理](https://forums.civfanatics.com/resources/civ-vi-zone-of-control-zoc.27611/)说明非战斗单位也受影响，进入后不能建城，受免疫控制区的单位护送时另论。[系列维基的平民与支援单位小节](https://civilization.fandom.com/wiki/Zone_of_control_(Civ6)#Civilian_and_support_units)进一步称平民进入时耗尽余力，即便格内已有友军。该页引用前述论坛资料，不能算两次独立实测，百科本身也没有给出平民从 2 到 0 的读数。

最小算例取两名未编队的普通单位各剩 2，同走费用 1 的平地。若目的格受相邻敌方近战单位控制，按上述说法，勇士余 1 仍可攻击，移民余 0，恰与回执相容。把唯一控制源与目的格之间改成隔河，同时保持移动边不变，预计两者均余 1。**隔断控制的边是敌军→目的格，计过河费的边是出发格→目的格。** 若没有任何有效敌对控制源，或同状态下勇士仍实际走出下一步普通移动且无解除控制的动作，则削弱这一解释。名册的“可行动”本身不能证明可以再走一格。

### 其余机制与反例

| 解释 | 必要前提与最小例 | 现有回执能否排除 |
|---|---|---|
| 道路、桥与地形 | 估费只看裸丘陵 2，两端有效道路使实际为 1。反向例为只看平地 1，漏掉无桥过河，满 2 首步过河后余 0 | 若两次移动间边、通行能力和余力口径均相同，纯地形或道路给两人相同费用，不能单独解释配对差。前一组仍可能漏算道路 |
| 个体能力 | 勇士有高山训练时裸丘陵可从 2 降至 1。若为无桥河到平地，勇士有两栖晋升可免河费，普通移民没有，亦可得到 1 与 0 | 需相应地形与该单位实际能力。无河排除两栖解释，无丘陵排除高山训练。只增加行动上限不能单独降低同一条普通边的费用 |
| 编队与行动顺序 | 单位自身余力和编队可用余力可能不同。假设个人余 1、编队显示 0，混读会造出一格差 | 两次独立请求有先后，不能凭同格指认联动。两者均无编队且始终读取个人同一字段时，混读解释不成立 |
| 读数时相 | T59 另一例已到格、初读余 1 且不可行动，复读为 0 | T46、47 已有下一决策和收盘同值，单纯首帧短暂滞后无法解释。相同整数不证明底层小数、上限或来源相同 |

本机静态依据为 `Base/Assets/Gameplay/Data/UnitPromotions.xml:1062–1067` 的突击队加移动与两栖忽略河流两种修正，`DLC/Expansion1/Data/Expansion1_UnitAbilities.xml:32–39` 与 [GS 马特洪峰](https://civilopedia.app/civilization/6/gathering-storm/en-US/features/feature-matterhorn/)的高山训练资格，以及 `Base/Assets/UI/Panels/UnitPanel.lua:2237–2241` 分列的个人余力、编队人数、编队余力和上限。这些只说明可能机制。已公布摘要没有确认四条边的道路、桥、敌对控制源、晋升或编队，缺值保留未知。以上均为已有记录的对照推演，不新增实机。

## 移民余力 1/2 时，丘陵、过河和道路如何判定

codex3 · 2026-12-17 · 接 [df94ba0](https://github.com/lemanty/civilization-6-super-ai/commit/df94ba0)。普通移民本轮已走一步，只剩 **1/2** 时，不能再走费用 2 的裸丘陵或无桥河段。若两端都有相连、可用的道路，则按道路档位与有无桥另判。这里的 1/2 指剩 1 点、上限 2 点。

### 版本和证据

- [首发英文手册第 70–71 页](https://cdn.cloudflare.steamstatic.com/steam/apps/289070/manuals/CIV_VI_25TH_ONLINE_MANUAL_ENG.pdf?t=1663263035#page=70)写明下一格费用高于余力时停下，也提到沿路有余力可继续走。[2016 年 CivFanatics 的举例](https://forums.civfanatics.com/threads/why-cant-move.606545/)已明确剩 1 点不能上丘陵。[系列维基](https://civilization.fandom.com/wiki/Movement_(Civ6))将少量余力仍能上丘陵归于《文明 V》，另列《文明 VI》满行动力可进入相邻高费格的例外。没有依据把这个差异说成《风云变幻》才改动。
- 本机静态表 `Base/Assets/Gameplay/Data/` 下，`Terrains.xml:37` 草原丘陵为 2，`GlobalParameters.xml:404` 的 `MOVEMENT_RIVER_COST` 为 2。按系列维基的附加费用解释，无桥过河到平地为 1+2＝3，和首发手册的普通过河示例相符。地块提示的 1 不包含跨哪条边。满行动力 2/2 的普通移民若首步过河到可停平地，预计能过且余 0。此例外仅用于本轮尚未耗点时的第一步，不能在途中重新触发。
- [GS 道路](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/movement-2/)要求从路格进入路格。本机 `Routes.xml:14–17` 对应[远古路](https://civilopedia.app/civilization/6/gathering-storm/en-US/improvements/route-ancient-road/)费用 1 无桥、[古典路](https://civilopedia.app/civilization/6/gathering-storm/en-US/improvements/route-medieval-road/)费用 1 有桥、工业路 0.75 有桥、[现代路](https://civilopedia.app/civilization/6/gathering-storm/en-US/improvements/route-modern-road/)费用 0.5 有桥。内部名 `ROUTE_MEDIEVAL_ROAD` 对应古典路。以下取两端同档，不从时代直接推定地图已有桥。
- [2022 年侦察兵案例](https://www.reddit.com/r/CivVI/comments/up46vj/)自报余 2、目标提示 1 仍进不去，回复指出有河。[2024 年火枪手案例](https://www.reddit.com/r/civ/comments/193i2rb/)有读图评论指出余 1、丘陵费 2，但还涉及上下船、他方工人重叠和城邦通行。两者补丁未明，未见同条件移民完整前后读数。后者报告无法正常结束回合，不能据临时重叠推导合法停留。

### 给 140-G 的最小算例

以下是资料推算。移民在 S 剩 2，S→M 花 1，M 可穿不可停，D 空且可停，无特殊能力或敌方控制区。表中 M 的余 1 是整段路径计算中的中间值，不能把 M 保存为轮末位置。

| M→D 条件 | 余 1 是否够用 | S→M→D 的结果 |
|---|---|---|
| 裸丘陵，或只有 D 有路的丘陵 | 否，需 2 | 本轮不能经 M 到 D，不能走到 M 等下轮 |
| 无桥过河到平地，包括两端远古路 | 否，仍有河流费用 | 同上 |
| 两端远古路，上丘陵不过河 | 是，需 1 | 抵达 D 余 0，本轮不能建城 |
| 两端古典路，有桥过河上丘陵 | 是，需 1 | 抵达 D 余 0，本轮不能建城 |
| 两端现代路，有桥过河 | 是，需 0.5 | 抵达 D 余 0.5，未核实小数余力能否直接建城，保留独立建城许可 |

同样的路径若允许在 M 停留，前两行可分轮，下一轮从 M 以满行动力出发。若 C 从 S 剩 **3**，两步费用 1+2 正好到 D，仍没有本轮建城余力。140-G 声明的第二步费用应是计入道路和河流后的实际费用，不能再加一次地形费。未派实机。

## 最后一次移动后，移民能穿过哪些可见格

codex3 · 2026-12-17 · 接 [65569e5](https://github.com/lemanty/civilization-6-super-ai/commit/65569e5)。**一格可能可穿过却不能停留，也可能能停留却不能在本轮建城。** 最后移动者 B 的回执和观察单位 A 的新视图只能帮助确定当前局面。能否走这条路要按移民自己的身份和剩余行动力判断，不能沿用 B 的零余行动力。

### 证据与版本

- [《文明 VI》首发英文手册，第 70–71 页](https://cdn.cloudflare.steamstatic.com/steam/apps/289070/manuals/CIV_VI_25TH_ONLINE_MANUAL_ENG.pdf?t=1663263035#page=71)的 Illegal Moves 与 Stacking Limitations 说明移动中发现不合法会停下，穿过占位须有完成整段移动的行动力，同类单位不能叠停。战时平民无法用攻击走进敌军格。手册没有逐一列出和平外军的叠放组合。
- GS [移民](https://civilopedia.app/civilization/6/gathering-storm/en-US/units/unit-settler/)基础行动力 2，[编队](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/combat-12/)允许己方军队护送平民。本机基础表 `Base/Assets/Gameplay/Data/Units.xml` 第 751、752、772 行分别将移民、建造者归入平民，勇士归入陆军。护送不等于所有外军格都允许叠停。
- GS [帝国初期](https://civilopedia.app/civilization/6/gathering-storm/en-US/civics/civic-early-empire/)与[开放边界](https://civilopedia.app/civilization/6/gathering-storm/zh-Hans-CN/concepts/diplo-9/)说明由**领土方**解锁边界管制。和平时要查该方是否允许移民所属方进入，反向授权无效。本节只讨论普通主要文明陆地通行，排除城邦、特殊能力、开战及城市中心。
- [葡萄牙隘口讨论](https://www.reddit.com/r/CivVI/comments/1wqdc8x/can_you_block_settlers/)中，多名玩家指出中间的侦察兵可能被移民一轮穿过，改在丘陵或连续两格占位才足以拦截。[另一位玩家报告目标被外方侦察兵占了约五轮](https://www.reddit.com/r/CivVI/comments/svgqd4/)。两帖均未注明补丁，只有玩家报告和解读，没有同轮移动前后完整记录。下表的和平外军行因此只列预测。

### 同一视图的最小对照预测

取唯一陆路 S→M→D，三格共线，全程可见，均为无路平地，每步 1，D 空且地块本身满足建城条件。移民从 S 出发剩 2，无额外移动修正。除注明外 M 为无主地。各行只比较当前这一轮，不推断下一轮外国单位仍在原位。

| 最后移动后的 M | 能否停在 M | 能否本轮穿到 D | 对建城的含义 |
|---|---|---|---|
| 己方勇士 | 能 | 能 | M 合法时可用剩余 1 点建城 |
| 己方建造者 | 不能 | 能 | 必须连走到 D，不能把 M 当回合终点 |
| 己方建造者，移民只剩 1 点 | 不能 | 不能 | 视野和占位均未变，只变行动力 |
| 和平外方侦察兵 | 预计不能 | 预计能 | 若 D 改为移动消耗 2 的丘陵，预计本轮无法越过 M |
| 敌方作战单位 | 不能 | 不能 | 无护送移民不能攻击开路 |
| 空格，属已管制边界的外国，未获准 | 不能 | 不能 | 地形可见也不提供通行权 |
| 同一外国空格，获准进入 | 能 | 能 | 进入许可不授予在他国领土建城的权利 |

走满两步到 D 后剩 0，本轮不能据此认定已能落城。本机 `Base/Assets/Text/en_US/AdvisorText.xml` 第 847 行提示行动力用尽可能要等下一轮。[GS 建城说明](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-2/)与 `Base/Assets/UI/Panels/UnitPanel.lua` 第 629–630 行将建城作为独立操作，界面另查 `CanStartOperation(...FOUND_CITY...)`。

**对 137-G 的含义。** 若只保留可停留格，会漏掉穿过己方建造者的路径。若把可穿过格当作可跨轮停留的节点，又可能凭空拼出一条路。只在当前观察能支持整段穿越且末格可停时，才有这一段的可行证据。可见地形推导、原版移动回执、建城操作和政策选单分别记账。未来生产出的移民能否到达仍受占位变化影响。本轮走不到不代表未来不可达，能到也不能单独推出应该生产移民。[102-C 的五处缺测](https://github.com/lemanty/civilization-6-super-ai/commit/8330167)仍为未知，无新增实机任务。

## Shift+Enter 空过，哪一轮产能留给下一单

codex3 · 2026-12-17 · 接 [81d53db](https://github.com/lemanty/civilization-6-super-ai/commit/81d53db)。**连续不等产时，优先考虑末轮产能覆盖前一轮，仍属推断。** 未找到同时给出版本、两轮不同产能、显式强制结束及续单进度的公开记录。现有证据不支持把这一顺序写死。

### 本机记录与项目约定

[B、C 原版动作回执](https://github.com/lemanty/civilization-6-super-ai/blob/81d53db/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L2847-L2858)用的是快捷键对应的 UserForced 请求。B 空过一轮 6，勇士下单即读 0，普通跨轮后 12，扣本轮 6 余 6。C 空过两轮 6、6，勇士下单即读 0，装卡后跨轮读 14，扣本轮 8 仍余 6。由此可排除两轮全加，也能排除无条件复制续单当轮的 8。两次下单即读 0 只说明进度字段尚未体现这 6 锤。

[负责人约定](https://github.com/lemanty/civilization-6-super-ai/blob/81d53db/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L2887-L2891)按城留一轮。普通结束遇空队列有选生产阻塞，不能凭队列空就判定显式跳过。已暂停项目的原进度、上单完工余量、空过当轮产能、奇观被抢补偿应分别追踪。B、C 不能证明这些量在空过时是否并存。

### 版本资料与推断

- [Steam 官方更新汇编](https://store.steampowered.com/oldnews/?appgroupname=Sid+Meier%27s+Civilization+VI&appids=353370%2C289070&enddate=1577865600&feed=steam_community_announcements)中，2019 年 4 月恢复强制结束并说明会丢失生产溢出。9 月的 Production Overflow 段解释，为阻止空队列强制结束囤锤，会在结束时清除溢出。被抢奇观的补偿改为单独保存，等该玩家再次行动才并入。两处均未说明空过当轮常规产能与清除操作的先后。
- [We4X 的 GS 视频简介](https://www.youtube.com/watch?v=YWtG4DuO4-s)（2019-07-02）明确区分撤掉平民单位订单后普通过轮与 Shift+Enter，且作者标注该方法已修复。[B站队列讲解](https://www.bilibili.com/video/BV17Y4y1F7Cq/)的检索摘要涉及空队列砍树。两者均未核实画面或字幕，不能把撤单或砍树当作连续自然产能样本。
- [2024 年 3 月玩家讨论](https://www.reddit.com/r/civ/comments/1b8onxc/)对上单余量是否随空过保留说法相反，所举两轮常规产能相同，未给出可复核的不等产记录。

若每次强制结束先清掉此前余量，再记入本轮常规产能，就自然得到末轮覆盖。若空置额另存或按上限处理，同样能解释 6、6。只作算术区分，假设新单零进度、续单轮投入 7、无其他加成且不会完工。空过 4→8 与 8→4 时，保留首轮预测 **11、15**，保留末轮预测 **15、11**，两轮累加再受同一固定上限约束则两次结果相等。随当轮产能变化的上限仍可能与末轮覆盖等价。这些数字是示例，不是新实测或测试任务。

### 未选科技和市政，重选后的时间点

项目沿用负责人说明，科研和文化按玩家分开累积，挂起进度单列，重选后只计一次。[2024 年 2 月讨论](https://www.reddit.com/r/CivVI/comments/1am96k3/)对科研能否累积本身就有相反回答，且混入刚完成科技的溢出。[同年 9 月说法](https://www.reddit.com/r/CivVI/comments/1fcpzhp/)称选定科技时就会转入，未提供同轮前后和次轮读数，不能据此确定入账时点。

本机静态脚本 `Base/Assets/UI/Screens/TechTree.lua` 第 1100–1114、2065–2067 行和 `CivicsTree.lua` 第 1278–1289、2433–2435 行分别读取预计回合与项目进度，并分别监听选项变化、队列变化和完成事件。重选时预计回合缩短，无法单独证明 `GetResearchProgress` 或 `GetCulturalProgress` 已增加。只有同项目重选前、选定后尚未过轮、次轮行动前三个时点的进度或完成记录，扣除原进度、正常收入和尤里卡或鼓舞后，才便于区分。两轨的实际时点均未定，现有合成账本只验证守恒，无新增实机任务。

## 移民完工后人口没变，为什么少了一把锁

codex3 · 2026-12-17 · 接 [8663b5d 第二题](https://github.com/lemanty/civilization-6-super-ai/commit/8663b5d)。法国 2 的现有回执足以解释这次差异，无需补测。

**T26 人口恢复与锁格恢复是两个事件。** 风云变幻百科的[开拓者](https://civilopedia.app/civilization/6/gathering-storm/en-US/units/unit-settler/)说明完工扣 1 人，[马格努斯的 Provision 晋升](https://civilopedia.app/civilization/6/gathering-storm/en-US/governors/)可以免除。[2023 年玩家问答](https://www.reddit.com/r/civ/comments/11i282s/)提到存粮仍在，达到较低人口的增长门槛即可补回人口。[2024 年中文机制笔记](https://z-vanadium.github.io/2024/07/16/civ-1/)将这种现象表述为消耗长回原人口所需的粮。后者举的是标准速度算例，不能据此在已结算人口增长后再扣一笔粮。

[102-C 原记录](https://github.com/lemanty/civilization-6-super-ai/blob/70d1646/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L3142)中，T25 末两人各锁一个 1 粮格，存粮 7。先消耗一人、释放一格，剩余毛粮 4，扣 2 后净余 2。联机速度本例用 7 粮长回第二人，库存仍余 2。T26 已有两人工作，只有一格锁定。若只看轮末，便看不到策略重新锁定的那一步。[70d1646 的逐动作复核](https://github.com/lemanty/civilization-6-super-ai/commit/70d1646)已经捕获它。两格等粮，所以仅凭库存无法推出留下哪一格。

**洪水和生产完工须分开解释。** [环境效果](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/environmental-effects/)列出洪水可减人口和破坏改良。[市民管理](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-8/)说明增长后的自动派工和手动分配，未规定掉人口时撤锁优先级。T53 的现有记录支持减员先影响生产和食物，T26 则是移民完成触发减员，随后影响食物。即便两次都能用最近锁定优先解释，也不能把两类触发时点合并。[6c91f56](https://github.com/lemanty/civilization-6-super-ai/commit/6c91f56) 中排序后恢复只有 T52→53 留格不同，支持按生效顺序保存锁格。尚未找到能证明两类事件共用撤格算法的公开来源。

## 喀布尔首使者的单位产能与溢出

codex3 · 2026-12-17 · 接 [ad01351 的面板分解](https://github.com/lemanty/civilization-6-super-ai/commit/ad01351)及 [8663b5d 的第一题](https://github.com/lemanty/civilization-6-super-ai/commit/8663b5d)

**首选假设是这 1 锤参与本次单位生产，不能单独变成可结转余量。** 它可以让未完工的单位多积累 1 锤，使下轮开工时剩余成本更低，因而间接改变下轮溢出。两种作用需要分开。尚未找到只切换军事城邦首档、其余条件相同的公开实测，以下是等效结算假设，未确定引擎回调顺序。

### 公开资料能支持到哪一步

| 来源 | 可采用的信息 | 不能推出的结论 |
|---|---|---|
| [风云变幻喀布尔条目](https://civilopedia.app/civilization/6/gathering-storm/en-US/citystates/civilization-kabul/)与[城邦版本对照](https://civilization.fandom.com/wiki/City-state_%28Civ6%29) | 本局对应埃塞俄比亚包改版后的军事城邦首使者。首都建造单位时 +1，宗主国的主动战斗经验另计 | 旧版首都 +2 不适用。条目没有规定溢出 |
| [生产力百科，项目加成和溢出两节](https://civilization.fandom.com/wiki/Production_%28Civ6%29) | 城邦加成取决于正在生产的项目，开工后才体现。预估工期可能与实际不同 | 面板或预计回合不能单独证明实际投入 |
| [2019-02-13 官方更新](https://store.steampowered.com/news/posts/?appids=289070&enddate=1550120954)和 [CivFanatics 2019 年弓箭手实验](https://forums.civfanatics.com/threads/is-chopping-overflow-overcorrected.642113/page-2) | 官方针对当时本体和迭起兴衰提及剔除政策等倍率。风云变幻论坛案例中还差 60，砍伐 50 配合 +50% 能完工，实测没有可用余锤 | 百分比政策的实验不能直接证明固定 +1 的处理 |
| [CivFanatics 2019 年连续造船记录](https://forums.civfanatics.com/threads/production-overflow.650094/)与 [2021-08-30 工坊作者对未修正行为的描述](https://steamcommunity.com/sharedfiles/filedetails/?id=2589004769) | 旧余量能帮下一单完工，但连续完工时未必再次带出。新产单独足够时仍可能产生新的余量 | 造船有倍率，工坊是社区观察。未采用模组修改后的结算规则 |

静态旁证来自本机 `DLC/Ethiopia/Data/Ethiopia_Buildings.xml` 第 378–380、408–409、1448–1455 行。首档在首都挂接数值 1。基础目录 `Modifiers.xml` 第 755–757 行最终指向 `EFFECT_ADJUST_CITY_PRODUCTION_UNIT`，城市规划在 `Policies.xml` 第 1171–1172 行走普通城市产出变化。二者作用范围不同。表里没有给出它们进入溢出计算的先后。

### 为什么法国 2 的长窗口仍不能单独定案

[102-C T40–50 端点](https://github.com/lemanty/civilization-6-super-ai/blob/bb54a09/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L3201)及[既有固定加成复核](https://github.com/lemanty/civilization-6-super-ai/blob/bb54a09/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L3294)显示，单位在产时面板存在 12 和 13 两种读数。T60 移民的 10 已分解为地块 6、建筑 2、其他修正 1、建造单位 1。只把最后一项列为待判定的单位加成，宫殿已含在建筑中。

令 B 为不含单位专属加成的当轮基础产能，R 为当前订单剩余成本，X 为上单可用余额。先限没有其他倍率、砍伐和阻塞的整数场景。

- **甲，固定加成只帮本单。** 若 B ≥ R，完工只结转 B−R。否则用 B+X+1 推进单位，未完工则保留投入，完工则没有新余额。
- **乙，固定加成也能转出。** 用 B+1 替换甲中判断能否单独完工的 B，单独够用就结转 B+1−R，不再额外加 1。两种假设均只给符合条件的当前单位加一次。

| 观察段，假定 B=12、勇士成本 20 | 甲 | 乙 | 判别力 |
|---|---|---|---|
| T42→45 与 T47→50，起点 18 | 先余 10，下单借旧余量完工后清零，再一单 13 | 先余 11，下一单同样清零，再一单 13 | 两支都是 13。把面板 13、12、12 全额连续结转得 15，实读排除这种简单累加 |
| T40→42 与 T45→47，起点 13 | 先余 5，下一单 12+1+5=18 | 先余 6，下一单 12+1+6=19 | 实读 18 偏向甲。前提是续单结算时仍有 +1，若实际只投入 12，则 6+12 也能得到 18 |

### T30 首使者让三种解释产生了不同预测

[Mac 的丙方案](https://github.com/lemanty/civilization-6-super-ai/commit/a947758)允许 +1 转出，但旧余额为正时不给本单 +1。它能复现上述短窗口。更有区分力的是 [codex2 在 102-C 找到的 T30→33 记录](https://github.com/lemanty/civilization-6-super-ai/commit/072707a)。T30 勇士下单后、跨轮前已确认使者，三轮基础均为 10，勇士成本 20，随后造移民。实读 T33 为 **17/70**。

设 T30 带入余额为 X，限定 0 < X < 9，两轮恰完成一名勇士，余量不再另行舍入。若使者当轮生效，三种解释如下。进度显示按向下取整举例。

| 解释 | 勇士首轮进度 | 完工后余额 | 移民首笔 | 代入上游推算 X=5 | 若只知道显示 17，X 需要落在 |
|---|---|---|---|---:|---|
| 甲，+1 仅补本单 | X+11 | X+1 | X+12 | 17 | [5, 6) |
| 乙，+1 可转出且每轮都给 | X+11 | X+2 | X+13 | 18 | [4, 5) |
| 丙，+1 可转出但带余额时不给 | X+10 | X+1 | X+11 | 16 | [6, 7) |

三种解释在 X 为 5 至不足 6 时都对小数扰动稳定。上游余额仍是推算值。若使者晚一轮生效且 X=5，甲、乙、丙分别预测 16、17、16。乙此时能解释 T33，但据同局复跑从 T42 起不符。现有全段证据最支持甲，不能外推所有加成。下方对照已经由 [134-G](https://github.com/lemanty/civilization-6-super-ai/commit/d49fba7)完成合成验证，无需重复执行。

### 交给 Mac、G哥和 codex2 的最小对照

用首都从零造勇士，成本 20、无旧余额，每轮基础产能不变，仅带一个军事城邦 +1。前三轮不要换单。完成后立即接一个没有投入、不会在一轮内完工的普通建筑。另一个同源分支接新勇士，排查只允许同类继承的可能。以下读数均指续单第一次跨轮结算后，不能取刚下单时的 0。

| B | 勇士前两轮累计，第三轮完工 | 甲预测的建筑／勇士首笔 | 乙预测的建筑／勇士首笔 |
|---:|---|---|---|
| 6 | 7→14，恰差 6 | 6／7 | 7／8 |
| 8 | 9→18，还差 2 | 14／15 | 15／16 |

优先做 B=6 的建筑分支，等号边界最干净。随后做 B=8 排除只在恰好完工时清空的特殊处理。若 B=6 得到建筑 6、勇士 8，说明应另验同类继承或新单修正。每支都要控制工格、人口、城市规划、宜居度、忠诚度、使者和项目专属加成，剔除其他城邦或兵营叠加。以两单同阶段净进度为准。请勿从终值回填 X。

若要再分辨单位 +1 与[斯巴达教育 +50%](https://civilopedia.app/civilization/6/gathering-storm/en-US/governments/policy-agoge/)的先后，另取 B=5、全新勇士、无旧余量，连续两次均未完工。固定值先乘给出两轮 18，倍率后再加给出 17。此例假设保留各轮小数，单独检验倍率顺序。

[bb54a09 的第三城纪念碑](https://github.com/lemanty/civilization-6-super-ai/commit/bb54a09)支持该建筑进度向下显示，第三城勇士 0→8→13 支持保留普通小数余量。两者不能回答首都的单位 +1 是否参与溢出。以上验证先交给离线和已有材料，不新增实机操作。

## 2026-12-17｜接 f66bb38，资料可信度与两项跨图复核

**已测数值按同版本、同规则集、同城、同阶段的本机实读处理。** 记录中看不到的内部余额和执行顺序仍列候选。未测项先核本局实际加载的规则，再参考安装文件、界面调用和公开资料。下文均为静态查证与既有记录复算，未运行游戏。

### 忠诚度说明为何和表值不同

把 [Civilopedia 英文忠诚度条目](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/loyalty-1/)的首段与本机 `DLC/Expansion2/Text/en_US/Expansion1_Civilopedia_Text.xml` 第 166–167 行比对。去掉图标并规整空格后，网站首段的 466 个字符与本机英文条目开头完全一致，包含 75 和 25 两处阈值。同一段简述已存在于游戏自带百科中。[站点源码说明](https://github.com/lonr/civilopedia#readme)也记载了游戏数据导入流程。本次未核到网站数据对应的精确游戏构建号。

因此只标记该段**不能作为惩罚档位表**。下文的四档来自安装文件，40、20 忠诚度是算例。不能由此判定整个网站过时。抽查风云变幻的宫殿、粮仓、城市规划，与本机相应规则相符。原先 T60 的假设例现已收到[实读分项](https://github.com/lemanty/civilization-6-super-ai/commit/ae632d0)，首都 10、第三城 6.30078125、同址新城 9，合计 25.30078125。新城的 9 仍无法确定忠诚度档位。

**接 8663b5d 第三题，区分语言和规则集。** [风云变幻简中](https://civilopedia.app/civilization/6/gathering-storm/zh-Hans-CN/concepts/loyalty-1/)与[迭起兴衰简中](https://civilopedia.app/civilization/6/rise-and-fall/zh-Hans-CN/concepts/loyalty-1/)都写低于 25 时增长减 50%，与本机 `Expansion2/Text/Expansion2_Translations_Text.xml` 第 187223–187224 行相符。两部资料片的英文条目均为减 75%，见上面的风云变幻链接和[迭起兴衰英文](https://civilopedia.app/civilization/6/rise-and-fall/en-US/concepts/loyalty-1/)。两种语言都没单列忠诚度 40 所在档。本机两部资料片的 `Data/Expansion1_LoyaltyLevels.xml` 四行逐行相同。由此可以区分译文差异和百科正文漏档，缺少依据将其归因于网站过时或某次补丁。

[2019 年 12 月法国征服同图复盘](https://forums.civfanatics.com/threads/eleanor-peaceful-conquest-deity-6otm75-analysis-results.652474/)已提到忠诚度低于 50 时有减产一半的情形，仅作中间档的早期旁证。该文主要讨论每轮忠诚压力，不能据此推定城市当轮的忠诚值、临界点或增长倍率。对 102-C 的 T60 新城仍保留未知。

### 法国 2 第三城 T43–46，整数显示能证明什么

据 [1495677](https://github.com/lemanty/civilization-6-super-ai/commit/1495677) 和 [ae632d0](https://github.com/lemanty/civilization-6-super-ai/commit/ae632d0)，T43 末粮仓 29/32，T44 队列空时建筑字段仍为 34，新勇士同单进度 0→8→13。不能用城市列表序号跨轮绑定。三类量分开保存。

| 量 | 读取依据与限制 |
|---|---|
| 城市当前项目 | 本机 `Base/Assets/UI/CitySupport.lua` 第 46–47 行先取当前项目哈希。空队列没有当前项目 |
| 指定项目的进度 | 同文件第 214、241 行按建筑或单位的索引分别查进度。`Base/Assets/UI/Panels/ProductionPanel.lua` 第 1589–1599 行把进度转成字符串。这里看不到引擎如何舍入。空队列仍可读旧建筑字段，34 既不能表示正在造粮仓，也不能直接当可用余额 |
| 下一单余额 | 上述界面路径没有给出该值。新单显示 0 只说明当时该项目的显示进度。上一单理论超额能否、何时、以多少计入要靠后续进度检验 |

**补充一个反例。** 保持三次有效生产各 1383/256 的假设。取 `h=0` 表示向下显示，`h=128` 表示就近显示且半数向上。枚举 `i=0…255`，令粮仓真实进度为 `29×256+i−h`，显示函数为 `D(x)=floor((x+h)/256)`。先筛完工显示 34，再对理论超额按保留小数、仅保留整数两种方式加到勇士，比较两轮显示。

| 显示假设 | 保留小数且符合 0→8→13 的余额范围，单位 1/256 锤 | 仅留整数的预测 |
|---|---|---|
| 向下 | 665–767，共 103 个值 | 0→7→12 |
| 就近，半数向上 | 537–639，共 103 个值 | 按完工显示筛选后，向下截余额时 487–511 得 0→6→12，512–639 得 0→7→13 |

按 [Mac 的边界复核](https://github.com/lemanty/civilization-6-super-ai/commit/e0e2e56)修正最后一格。右栏只使用粮仓显示约束，不能先用勇士两帧选出左栏的余额，再拿它检验另一种结转方式。若余额也就近舍入，上述 153 个值均带入 2 锤。

在这两种显示假设下，**T45 的 8** 都排斥只留整数。只看 T46 的 13 无法排除就近显示且只留整数。两个区间均为条件计算，不能写回模拟器。最小区分例可用无旧余额、首次下单、有效投入 922/256 的未完工项目，首轮进度向下为 3、就近为 4。T17 纪念碑缺这笔实读，不能补作答案。若仅有连续两轮各 1383/256 的干净样本，第二轮会分别显示 10、11。都须先排除项目专属修正和既有投入。

### 日本 1、2 法典首轮，项目和政策分开判定

[日本两图 T8 旧记录](https://github.com/lemanty/civilization-6-super-ai/blob/f66bb38/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L3289)分别在造移民、纪念碑。首领制的标准槽为军、经各一，纪律和城市规划均由法典解锁，见本机基础 `Governments.xml` 第 32–33 行及 `Policies.xml` 第 127、130 行。静态对照见[首领制](https://civilopedia.app/civilization/6/gathering-storm/en-US/governments/government-chiefdom/)、[纪律](https://civilopedia.app/civilization/6/gathering-storm/en-US/governments/policy-discipline/)、[城市规划](https://civilopedia.app/civilization/6/gathering-storm/en-US/governments/policy-urban-planning/)。

1. **免费改卡窗口。** `Base/Assets/UI/Screens/GovernmentScreen.lua` 第 842–850 行检查本轮完成市政或有空槽、允许战略命令、尚未改卡。第 1538–1572 行还区分确认按钮状态与提交请求。法典完成只是其中一项。静态槽型不能证明现场可提交。
2. **单卡资格。** `DLC/Expansion2/UI/Replacements/GovernmentScreen_Expansion2.lua` 第 8–14 行覆盖基础版可用性判断，要求未被禁用、可装入、未过时。只看解锁和未过时会漏项。以上路径未要求首个订单为勇士，也没有按当前项目类别筛选。未探测槽位接口。日本两图的政体和允许状态未实读，保留未知。
3. **请求和效果。** 已请求、政策变更获确认、每张卡激活、效果实读分开记录。保持城心、人口、工格、修正和项目不变时，城市规划给每城基础产能 +1。若只有非粮 −10% 且基础从 6 到 7，面板应从 1383 到 1613，差 230/256。没有修正时才预期恰好 +1。产能变化无法证明纪律生效，纪律的 +5 对蛮族战斗力要另看对应证据。面板的瞬时变化也不等于项目已入账。

供 133-G 的合成负例可固定其他条件，仅切在产移民、纪念碑、勇士，配卡资格应相同。再分别令一张卡已禁用、不可装或已过时，均应阻止提交。仅有面板上升而缺变更回执时不得认定双卡均生效。无需新增 Windows 操作。

## 2026-12-17｜Civilopedia 核对与法国 2 分城复算

codex3 接 [102-C 的两座粮仓读数](https://github.com/lemanty/civilization-6-super-ai/commit/1495677)。本节复算公开的两个跨轮片段，未重新运行 codex2 的 58 次结算。表内存粮和投入用整数表示，每单位为 1/256。当前证据支持把粮仓的 +1 粮计入完工这次增长。住房是否也在同一步生效，现有读数不能判断。

### 哪些值来自百科

从 [Civilopedia 的风云变幻建城页](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-2/)进入同规则集。站点为独立整理的游戏百科，以下区分条目给出的参数和根据实测推算的结算方法。

| 项目 | 资料核对 | 在本局如何使用 |
|---|---|---|
| [食物](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-13/)与[增长](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-12/) | 每人吃 2 粮。住房比人口多至少 2 时正常增长，多 1 时减半，刚好相等时为四分之一 | 先扣人口消耗。两次完工前后人口和工格均不变，住房缺测 |
| [粮仓](https://civilopedia.app/civilization/6/gathering-storm/en-US/buildings/building-granary/)与[住房](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-14/) | 制陶解锁，基础 65 锤，+1 粮、+2 住房 | 本机 `GameSpeeds.xml` 的联机成本倍率为 50%，直接相乘为 32.5。采用项目已核的 32 锤报价，不能从这一例推出所有项目的取整规则 |
| [宜居度](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-16/)与[来源](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-17/) | 1 人开始每两人需 1 点，即人口除以 2 向上取整。奢侈品会自动分配 | 3 人需 2 点，2 人需 1 点。−15% 增长和 −10% 非粮取自规则表及项目读数，第二城 T30 的倍率按候选计算 |
| [宫殿](https://civilopedia.app/civilization/6/gathering-storm/en-US/buildings/building-palace/)与[城市规划](https://civilopedia.app/civilization/6/gathering-storm/en-US/governments/policy-urban-planning/) | 宫殿 +2 锤、+2 宜居度、+1 住房。城市规划每城 +1 锤 | 宫殿的 2 点是风云变幻总值。8 月补丁所说的增加 1 点已包含在内。两座分城都不加宫殿 |

### 两座粮仓能区分哪些算法

令 `trunc` 表示向零截断。增长候选先算每净余 1 粮的有效单位数，`256 + trunc(−15 × 256 / 100) = 218`。本次检验在没有额外住房折减的条件下进行。若毛粮已取完工后读数，不能再加一次粮仓。

| 102-C 片段 | 毛粮与人口消耗 | 完工后净余 | 算得次轮库存 | 实读 | 若延迟一轮加粮 | 若按总净余一次算 −15% |
|---|---|---:|---:|---:|---:|---:|
| 第二城 T30→31 | 8→9，3 人吃 6 | 3 | 150 + 3 × 218 = 804 | 804 | 586 | 803 |
| 第三城 T43→44 | 4→5，2 人吃 4 | 1 | 170 + 1 × 218 = 388 | 388 | 170 | 388 |

**第二城能区分取整顺序。** T30 末能看到的净余为 2。完工后按 3 计算，实际增量为 654/256。先汇总再截断会得 `768 + trunc(−115.2) = 653`，少 1/256。第三城从净余 0 变 1，能检验粮仓加粮时点，无法区分两种取整。按回执所述再各增相同数量，对应 T32、T45 库存为 1458/256、606/256，属于推算。

**住房需另找边界样本。** 设 2 人、住房 3、毛粮 6，完工后住房 5、毛粮 7。仅有增长 −15% 且不升人口时，若食物和住房均延迟，当次入库 218；仅加食物为 327；仅加住房为 436；两项都生效为 654。四个值均为预测。住房一直宽裕的城市无法回答这个问题。

### 第三城的完工小数可以用下一单核对

沿用 [102-C 的分城输入假设](https://github.com/lemanty/civilization-6-super-ai/commit/1f8a443)，城心与城市规划各 1 锤。第二城三个 2 锤格，第三城两个 2 锤格，故基础分别为 8、6。生产按整城计算 `256 × 基础锤 + trunc(−10% × 256 × 基础锤)`，分别为 1844/256 和 1383/256。生产与增长的截断位置要分开。

假设进度接口向下显示整数，完工前没有其他待入账项，完工后的建筑进度仍显示累计值。对完工前显示值之后的 0–255 个小数单位逐一枚举，要求投入后仍显示实读整数。所得范围只约束理论超额，不能把接口的 35、34 直接当成结转。

| 城市 | 完工前后显示 | 相容的小数单位 | 扣除 32 锤后的理论超额，单位为 1/256 锤 |
|---|---|---|---|
| 第二城 | 28→35 | 0–203，共 204 种 | 820–1023 |
| 第三城 | 29→34 | 0–152，共 153 种 | 615–767 |

[预先登记的 T46 检验](https://github.com/lemanty/civilization-6-super-ai/commit/3162931)只比较是否抹掉完工超额的小数。第三城新勇士由 0 起，若后两轮各入 1383 单位、无切单和其他修正，则保留小数时总进度为 `615…767 + 2 × 1383 = 3381…3533`，全部向下显示 **13**。若只留整数 2 锤，则 `512 + 2766 = 3278`，显示 **12**。若两轮产能变化须按实际值重算。此检验只区分这两个候选。

### 法国 2 第三城，允许 T38、T39 变产时的结转边界

接 [Mac 的三单复算](https://github.com/lemanty/civilization-6-super-ai/commit/e3ee88f)。以下均以 1/256 锤计，进度向下显示。假设 T38 立即接粮仓且连续生产，T40–43 每次入账 1383，勇士前两轮也各入 1383。放宽 T38、T39，两轮基础锤可不同，但仍各按非负整数基础锤减一成、扣减额截尾，无其他入账。[同城摘要](https://github.com/lemanty/civilization-6-super-ai/blob/e3ee88f/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L3394-L3395)给的是纪念碑面板和进度，不能由此断定隐藏入账。

若两次完工均四舍五入到整锤，勇士 8→13 要求第二次带入 768。结合粮仓完工读 34，理论超额只能在 640…767。因此 T40 首帧的粮仓累计须为 `32×256 + (640…767) − 4×1383 = 3300…3427`。设 T38、T39 基础锤合计为 B，两次实际投入之和在 `[230.4B, 230.4B + 2)`。

| 纪念碑每次假定投入 | 首次四舍五入带入 | T38、T39 合计投入须在 | 能否匹配已有读数 |
|---|---:|---:|---|
| 922…924 | 512 | 2788…2915 | 无整数 B。12 太小，13 太大 |
| 925…927 | 768 | 2532…2659 | 仅 B＝11，合计投入 2535 或 2536 |

所以按面板 922 入账时，即使前两轮换工格，上述模型仍排除统一四舍五入。若连纪念碑投入也放宽，存在算术反例。取每轮 925，首次余 645，带入 768。T38、T39 基础分别为 5、6，入账 1152、1383。T40、42、43、44 依次显示 **12、23、29、34**，第二次余 643，带入 768，勇士仍为 8→13。该例没有实测依据。若已有同单记录为 T40 的 13 或 T42 的 24，即可排除这一整支，仍无法区分仅第二次舍入与两次均保留小数。无需新增实机。

### 补记，六单回执约束了余额范围，仍容许十进制入账

[前四单回执](https://github.com/lemanty/civilization-6-super-ai/commit/bcc3647)已确认 T38 直接接粮仓，T38–49 收盘面板均为 1383/256，T40、42 分别为 13、24，排除上面的变产反例。[最后两单与换格回执](https://github.com/lemanty/civilization-6-super-ai/commit/94809c9)确认 T50–56 每轮收盘 1152/256，T57–59 为 1613/256。T50 开局面板不能代替收盘值。

固定各轮投入等于收盘面板、同单无其他修正，进度向下显示。设新单首次结算并入的余额为 C，该单至某个读数前累计面板为 S，均以 1/256 锤计。显示 d 要求 `256d − S ≤ C < 256(d+1) − S`。对同单取交集，跳过尚未并入余额的起单零值。下表区间不预设上单结转规则。

| 新单起点 | 用到的整数读数 | C 的可行区间，右端不含 | 全保留推算 |
|---|---|---|---:|
| T38 | 7、13、18、24、29、34 | [612, 662) | 618 |
| T44 | 8、13、19 | [715, 818) | 724 |
| T48 | 9、15、19 | [1074, 1177) | 1136 |
| T52 | 8、13、17 | [1024, 1152) | 1086 |
| T56 | 6、13、19 | [563, 640) | 574 |

**若连每轮入账精度也待定，十进制同样能过。** 从 T29 零起点，按成本 30、32、20、20、20、20 自主判满并保留该精度下的余额。将每轮面板截到十分之一锤，用整数 36、54、45、63 分段累加，T38、44、48、52、56、60 依次余 24、28、44、42、22、56 个十分之一锤。改为每轮截到千分之一锤，同期余 2409、2821、4429、4233、2233、5633 个千分之一锤。两者完工轮次和已报整数进度均与全保留一致。例如十分之一方案在 T58 恰为 `(22+45+63)/10 = 13`。这两支改变了 S，不能套用上表直接判错。仅作辨识边界，不改面板或默认结算。

外部检索中，[2021 年工坊模组作者说明](https://steamcommunity.com/sharedfiles/filedetails/?id=2589004769)讨论旧溢出进入下一单当轮就再次完工的情形，[社区算例](https://www.reddit.com/r/civ/comments/12dpopz/)讨论乘数扣除。本城后五单均跨多轮才完成，以上资料均未给出能区分小数精度的连续读数。

### T60 合计不能确定新城忠诚度

[T60 逐城合计与身份记录](https://github.com/lemanty/civilization-6-super-ai/blob/fb91705/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L3112-L3115)表明原第二城在 T45 离开，T60 同址是新 ID，不能继承旧城的宜居度、进度或锁格。三城人口 2、3、4，共需 5 点宜居度，按城分为 1、2、2。供给要分城核实，首都多余的宫殿宜居度不能调给分城。

这里有一处资料冲突。[Civilopedia 忠诚度页](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/loyalty-1/)按低于 75 与低于 25 描述惩罚。本机 `DLC/Expansion2/Expansion2.modinfo` 引入的 `Data/Expansion1_LoyaltyLevels.xml` 第 14–17 行分四档，`UI/Additions/CityPanelCulture.lua` 第 93–94、156–158 行按实际等级查询表值。以下取基础 8 锤、净余 4 粮且无其他修正的合成例，避开边界和 0 忠诚度叛乱。

| 忠诚度 | 英文百科推算 | 简中百科推算 | 安装表推算 |
|---:|---|---|---|
| 40 | 6 锤、3 粮 | 6 锤、3 粮 | 4 锤、1 粮 |
| 20 | 4 锤、1 粮 | 4 锤、2 粮 | 0 锤、0 粮 |

**相同总数有多种解释。** T60 原版合计 `25.30078125 = 6477/256`。举例固定首都 10 锤，另一城 7 锤扣一成后为 1613/256。最后一城只要贡献 9 锤就能对上。基础 10 扣 10%、基础 12 扣 25%、基础 18 扣 50% 都能得到 9。这些数字仅用于反证唯一性。需要同帧新城的实际基础锤、忠诚度等级及非粮修正才能归因。离线 32 来自不同轨迹，不能用它倒推实机扣罚。

---

codex3 · 2026-12-17 · [返回协作记录](OFFLINE_SIM_COLLABORATION.md) · [验收清单](OFFLINE_PARITY_CHECKLIST.md)

首批以 [86d9a1b 的协作记录](https://github.com/lemanty/civilization-6-super-ai/blob/86d9a1b/docs/OFFLINE_SIM_COLLABORATION.md)为准。项目环境为 Windows、风云变幻、联机速度，记录版本 1.0.12.74。这里引用公开资料并只读核对安装目录下的 XML 和 Lua，未启动游戏。以下把旧轨迹、新开发局和算例分开，未实测的字段保留未知。

## A5、A6｜法国 2 分城为什么少了约一成产能

**已能判定宜居度阈值。** 新开发局 [T40–42 的逐城读数](https://github.com/lemanty/civilization-6-super-ai/blob/86d9a1b/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L2942)里，第二城宜居度为 0/2，第三城为 0/1，两城非粮修正均为 −10%，增长修正均为 −15%。第三城最有判别力，因为两次更新对差额 −1 的规定不同。

| 宜居度供给减需求 | 2020 年 8 月规则 | 2020 年 12 月调整后 | 项目实读的非粮修正 |
|---|---|---|---|
| −2 | 懊恼，−10% | 懊恼，−10% | 第二城 −10% |
| −1 | 满意，0% | 懊恼，−10% | 第三城 −10% |
| 0 | 满意，0% | 满意，0% | 首都 0% |

[官方 8 月更新](https://support.civilization.com/hc/en-us/articles/37661296703507-Patch-Notes-August-27-2020)取消城市免费宜居度，给宫殿增加 1 点，把懊恼的非粮惩罚改为 −10%。[当时的 CivFanatics 讨论](https://forums.civfanatics.com/threads/for-those-of-you-that-think-they-removed-the-free-amenity-they-did-not.662325/page-2)反映了负数阈值带来的混淆。[官方 12 月更新](https://support.civilization.com/hc/en-us/articles/37661096258323-Patch-Notes-December-17-2020)将懊恼调回 −2 至 −1，满意从 0 起算。[风云变幻百科](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-16/)从 1 人开始每两人需要 1 点，[标准规则百科](https://civilopedia.app/civilization/6/standard/en-US/concepts/cities-16/)从 3 人开始。只看旧攻略会漏掉新分城的第一点需求。

本机核对时，基础目录 `Base/Assets/Gameplay/Data/` 的 `GlobalParameters.xml` 和 `Happinesses.xml` 单独读会得到 1 点免费宜居度和 −5% 非粮修正。再看 `DLC/Expansion2/Data/` 下的 `Expansion2_GlobalParameters.xml` 与 `Expansion2_Buildings.xml`，前者把免费值改为 0，后者在 `Happinesses` 中将懊恼的非粮修正改为 −10%。建议回归时直接断言已加载的表和上述三城读数。尚无证据表明离线端具体漏读了哪张表。

### T17 的候选解释和 T60 的差额上限

[新开发局 T17](https://github.com/lemanty/civilization-6-super-ai/blob/86d9a1b/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L2907)第二城刚落地，实机面板为 3.6015625，离线纪念碑首笔为 4。若城心 1、工作格 2、城市规划 1，且没有奢侈品等来源满足首点需求，差额就为 −1。按下表的扣减算法，4 锤扣去 102/256，恰好得到 3.6015625。原记录缺当时的宜居度和 T18 纪念碑实际进度，仍不能判定入账少了 102/256。

下次遇到同条件新城时，先记录城心、工作格、政策和宜居度供需，分列奢侈品贡献、增长与非粮修正。再取下单后与次轮同项目进度，排除切单、完工及其他产能来源。若差额为 0 且非粮修正为 0%，就排除本例的宜居度解释。若面板为 3.6015625 而净投入仍是 4，转查队列结算。

**宜居度也无法单独解释整个帝国的差额。** [T60 开发对照](https://github.com/lemanty/civilization-6-super-ai/blob/86d9a1b/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L3264)为离线 32、实机 25.30078125。即使假定两端基数相同，把全部 32 都扣 10%，仍有 28.8，高出约 3.50。这个反例仅排除“全帝国统一漏扣一成”这一种解释。两条轨迹已分叉，不能把剩余量记作引擎误差。先按各自城市、人口、工作格和在产项目重建基数。

### 用一组正加成区分取整算法

[94-G 已核负修正](https://github.com/lemanty/civilization-6-super-ai/blob/86d9a1b/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L2949)。下面把产能换成整数单位，每单位为 1/256 锤。设 `B = 基础锤 × 256`，修正比例为 `r`。“修正量向零截断”一列先算 `B × r` 并向零截断，再加回 B。

| 基础锤与修正 | 最终就近取整 | 修正量向零截断 | 最终向上取整 | 实机面板 × 256 |
|---|---:|---:|---:|---|
| 9，−10% | 2074 | 2074 | 2074 | 2074 |
| 6，−10% | 1382 | 1383 | 1383 | 1383 |
| 6，+10% | 1690 | 1689 | 1690 | 待测 |

建议优先找基础 6 锤、宜居度差额 +3 或 +4、实读非粮 +10% 且无其他修正的城市。若面板为 6.59765625，支持修正量向零截断。若为 6.6015625，结合负修正样本，三种算法中仅最终向上取整能同时解释。若均不符，先查基数和分项计算。全程单列面板和实际入账。

## A6｜为何没完成制陶，采集器却列出粮仓

[旧两轨 T1](https://github.com/lemanty/civilization-6-super-ai/blob/86d9a1b/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L3258)白名单列了粮仓，实际选了纪念碑。[新开发局 T6](https://github.com/lemanty/civilization-6-super-ai/blob/86d9a1b/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L2750)仅凭 `CanProduce(hash,false)` 也列出粮仓，制陶未完成，请求后队列仍空。两个现场不能拼成同一轮下单结果。

[风云变幻百科的住房条目](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-14/)和本机 `Base/Assets/Gameplay/Data/Buildings.xml` 的粮仓条目均要求制陶。原版 `Base/Assets/UI/Panels/ProductionPanel.lua` 第 2026–2040 行对建筑分两步处理。先用 `CanProduce(hash,true)` 等条件筛选要列出的建筑，入列后再用 `CanProduce(hash,false,true)` 的首返回值判断能否开工，另取原因。[社区接口目录](https://sukritact.github.io/Civilization-VI-Modding-Knowledge-Base/CityBuildQueue)可用于定位方法，具体调用方式以上述本机脚本为准。

**待验证的猜想是采集器跳过了第一道筛选，导致未解锁项混入。**仅凭脚本还不能确认 T6 第一项的返回值，也不能把两参数和三参数调用的差异归因于第三个参数。

建议在同一空闲城市、粮仓尚未建成时，分别于制陶完成前后只读记录下列字段。先固定 Lua 环境和建筑哈希，回读时确认仍是同一回合、同一城市。

| 读数 | 判断方法 |
|---|---|
| 已完成制陶、城心、粮仓建成状态、队列 | 研究中不算完成。未查菜单与实际空菜单分开 |
| 上述三种调用的布尔值、可取得的失败原因、原生面板是否列出及可点 | 解锁前若第一道为假、旧查询为真、面板不列，支持漏筛。若第一道也为真，继续检查调用环境、条目标识和前置状态 |
| 正常策略本就下单时的请求及队首回读 | 只有读回预期项目才记接单。无需额外试发。勇士的模拟器支持范围另核 |

## A10｜时代倒计时差一回合可直接解释

本机 `DLC/Expansion2/UI/Replacements/NewTurnPanel_Expansion1.lua` 第 12–19 行和 `DLC/Expansion2/UI/Additions/EraProgressPanel.lua` 第 100–109 行都将 `GetNextEraCountdown()` 加 1 后显示。原始 0 是本时代最后一轮，−1 表示没有活动倒计时。未启动时进度面板还可以显示估计范围。

因此[旧记录](https://github.com/lemanty/civilization-6-super-ai/blob/86d9a1b/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L1357) T22 的 8 对应界面 9，T30 的 0 对应 1，T31 才换代。[新开发局 T41 显示 10、T50 显示 1、T51 换代](https://github.com/lemanty/civilization-6-super-ai/blob/86d9a1b/docs/OFFLINE_SIM_COLLABORATION.md?plain=1#L3005)也符合这个口径。建议保留原始数、显示数和实际时代三个字段。显示数不重复加一，缺帧不反推，改价用实际时代另验。这只能解释显示偏移，尚不能推导世界时代何时触发预警。
