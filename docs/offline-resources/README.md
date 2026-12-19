# 文明 VI 离线环境规则与资源目录

适用范围为《风云变幻》常规规则、联机速度，当前对照版本为 Windows 1.0.12.74。整理日期 2026-12-18，维护人 Codex3。

| 入口 | 适合解决的问题 |
|---|---|
| [官方资料与本机文件](official.md) | 去哪里查参数、资料片覆盖、UI 读数和补丁变更 |
| [社区代码与规则实测](community.md) | 17 个仓库的具体文件、许可和限制，含视野、宜居度与战斗反例 |
| [19 条 SQLite 只读查询](queries.md) | 从同规则 Gameplay 表查基础值、关系和条件，按问题独立执行 |
| [项目机制核查](../OFFLINE_MECHANICS_RESEARCH.md) · [协作回执](../OFFLINE_SIM_COLLABORATION.md) | 查本机同条件数据、已排除的解释与尚缺的证据 |
| [开局资料库](../OFFLINE_OPENING_SOURCES.md) · [征服评分草案](../PVP_COMBAT_SCORING.md) | 玩家战术、对局线索与奖励设计，和规则实现分开 |
| [T60 发展指数 D60-1](../DEVELOPMENT_SCORING.md) | 比较同开局的科技、文化、生产力和经济表现，含赋分公式与复算例 |
| [文明 VI 开局训练停滞调查](../NEURAL_TRAINING_RESEARCH.md) | 公开训练项目、三组等预算对照、同开局走法排序与教师撤除检查 |

## 当前最值得先看的三项

1. **视野少了哪些格。** 对比领土外一格、单位视线、历史迷雾和观察过滤。[U294 同帧回执](https://github.com/lemanty/civilization-6-super-ai/commit/6fbc03f)中四图领土侧都覆盖 19 格，勇士侧另有 4、4、0、5 格。固定给 24 格会过度揭示。先看[逐格判据](../OFFLINE_MECHANICS_RESEARCH.md#fog-fr1-u294)及 [Q2](queries.md#q2)。
2. **供给读对了没有。** [本机口径](../OFFLINE_MECHANICS_RESEARCH.md#amenity-allocation-u294)为供给减需求。当前批次 558 条原版读数与档位相符。两个外部项目的计算方式会产生不同偏差，见[反例](community.md#checks)。缺少分配明细时，保留水银受益城未知。
3. **生产差异来自面板还是队列。** 先用 [Q5](queries.md#q5) 查修正作用对象，再核[项目投入与结余](../OFFLINE_MECHANICS_RESEARCH.md#paired-191)。涉及工格增产时，对照[先结账、后换工的记录](../OFFLINE_MECHANICS_RESEARCH.md#yield-refresh-207)。

## 按验收模块找资料

编号与[离线验收清单](../OFFLINE_PARITY_CHECKLIST.md)一致。该表是资料索引，验收状态仍以项目记录为准。

| 编号 | 入口 | 最小可比较内容 |
|---|---|---|
| A1 规则与初始状态 | [Q1](queries.md#q1) · [官方与本机](official.md) | 地图身份、规则版本、启用内容、速度、初始投影。只有种子不足以对齐 |
| A2 移动 | [Q2](queries.md#q2) · [六角几何](community.md#checks) | 同一起点、行动力、边、路桥、占用和命令，比较实际落点与剩余移动 |
| A3 迷雾与资源 | [可见性判据](../OFFLINE_MECHANICS_RESEARCH.md#fog-fr1-u294) · [披露与分配实参](official.md#resource-visibility) · [Q3](queries.md#q3) | 世界可见、玩家可见、曾探索、目标单位可见和已披露资源分别核 |
| A4 落城、扩边、开拓者 | [城心](../OFFLINE_MECHANICS_RESEARCH.md#center-components-205) · [购地与工作范围](../OFFLINE_MECHANICS_RESEARCH.md#acquire-work-land-196) | 分开土地归属、工格、锁与产出。同总产出异落点沿用项目口径 |
| A5 市民、增长、宜居度 | [Q3](queries.md#q3) · [Q4](queries.md#q4) · [粮食读数](official.md#food-readback) · [人口与余粮](../OFFLINE_MECHANICS_RESEARCH.md#growth-cost-209) | 同城、同帧、同工格。人口变化、当笔入库、扣粮和下一轮可用劳动力分开 |
| A6 队列与经济 | [Q5](queries.md#q5) · [面板与项目](../OFFLINE_MECHANICS_RESEARCH.md#capital-unit-203) | 毛产出、百分比、成本、净入账、库存、旧投入与溢出 |
| A7 科技、市政与政策 | [Q6](queries.md#q6) · [Q5](queries.md#q5) | 前置、触发、解锁、装卡与生效，保留实际队列及收支 |
| A8 购买和改良 | [训练与购买](../OFFLINE_MECHANICS_RESEARCH.md#train-buy-197) · [建造者](../OFFLINE_MECHANICS_RESEARCH.md#builder-198) | 资格、支付、造价、格位、改良和次数消耗不可互推 |
| A9 区域、相邻和信仰 | [Q7](queries.md#q7) · [规划器](community.md#licensed) | 分别记录合法位置、每种相邻条件、实际宗教修正和最终收益 |
| A10 时代、总督、城邦、商路 | [总督](../OFFLINE_MECHANICS_RESEARCH.md#magnus-193) · [商路](community.md#licensed) | 任命与就职、使者与实际受益、起终点和每轮入账 |
| A11 对手与外部事件 | [首次接触](../OFFLINE_MECHANICS_RESEARCH.md#first-contact-204) · [Q8](queries.md#q8) | 对手行为、事件实际生效时点和本方已知信息分离 |
| A12 接入与回放 | [训练计划](../OFFLINE_TRAINING_PLAN.md) · [交接](../OFFLINE_SIM_FULLMAP_HANDOFF.md) | 决策前输入、合法动作、请求、确认、读回、下一帧 |
| A13 评分与防泄漏 | [验收清单](../OFFLINE_PARITY_CHECKLIST.md) · [负对照](community.md#checks) | 隐藏状态变化不应影响策略可用信息。评分不用于反调规则 |
| A14 战斗、占领、灾害等 | [战斗候选](community.md#checks) · [灾后工格](../OFFLINE_MECHANICS_RESEARCH.md#flood-yields-206) | 战力差、目标类别、城防与生命分层。灾害只按实际更新状态入账 |
| A15 单位涨价 | [Q2](queries.md#q2) · [并行训练](../OFFLINE_MECHANICS_RESEARCH.md#parallel-settlers-198) | 成本模型、既往数量、并行队列、付款与完成时点 |
| A16 区域涨价锁价 | [Q6](queries.md#q6) · [Q7](queries.md#q7) | 科技和市政的已完成项、放置前报价、放置后锁价 |
| A17 砍伐与收获 | [Q7](queries.md#q7) · [社区实验](community.md#experiments) | 资源与地貌、执行城、加成、实际队列与余量 |
| A18 区域折扣 | [验收公式与边界](../OFFLINE_PARITY_CHECKLIST.md) · [玩家实验](community.md#experiments) | 可参与类型、已完工数、该类已放置数和统计刷新时点 |

## 采用资料的顺序

- 判断实际结算，优先用相同版本、相同输入、相同阶段的本机前后读数。不同批次的样本数不合并。
- 判断静态数值，优先用该对局实际加载的规则表。补丁、安装目录与 UI 调用点用于解释来源。社区实现用于提出可检验的假设。
- 资料和项目记录冲突时，写清版本、字段、最小反例和剩余未知。优先复用开发记录，不从留出图或终局分数反推机制。
- 新增条目沿用“模块编号、具体文件或网址、固定版本、许可、可用部分、限制、项目回执”。仓库只收录说明、链接和自写查询，不收游戏文件、私有对局、地图种子或第三方源码包。
