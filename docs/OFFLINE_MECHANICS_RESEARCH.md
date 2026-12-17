# 文明 VI 机制核查笔记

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
