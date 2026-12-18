# 社区代码、开源许可与规则实测

[返回目录](README.md) · [官方与本机](official.md) · [只读查询](queries.md)

核查于 2026-12-18。下列 GitHub 链接固定到审阅时的提交。查过仓库中的说明、相关文件和许可文本，未安装、执行或把这些项目的代码并入模拟器。引用社区实现时记录提交号。复用代码前另核具体文件的署名、依赖和游戏自带部分，仓库许可不自动覆盖游戏资产或第三方数据。

<a id="licensed"></a>

## 一、能查到许可文本的项目

| 项目与许可 | 值得先读的文件 | 对本项目有用的地方与已知限制 |
|---|---|---|
| [Civ6 Optimizer](https://github.com/Staery/civ6-optimizer/tree/5a4daee2c3700770428967eb49fc6c749db836d3) · [MIT](https://github.com/Staery/civ6-optimizer/blob/5a4daee2c3700770428967eb49fc6c749db836d3/LICENSE) | [六角网格](https://github.com/Staery/civ6-optimizer/blob/5a4daee2c3700770428967eb49fc6c749db836d3/backend/domain/hexgrid.py#L50-L85)、[相邻计算](https://github.com/Staery/civ6-optimizer/blob/5a4daee2c3700770428967eb49fc6c749db836d3/backend/rules/adjacency.py)、[相邻测试](https://github.com/Staery/civ6-optimizer/blob/5a4daee2c3700770428967eb49fc6c749db836d3/tests/test_adjacency.py) | A2、A9。可借鉴环、距离、区域放置及相邻用例。坐标转换和世界横向环绕须单独核。其宜居度估算与本机冲突，见下文 |
| [Hemmelfort 中文模组笔记](https://github.com/Hemmelfort/Civ6ModdingNotes/tree/aeb4e11dbf310d9ad4f87f7d15d01c229ae856a9) · [MIT](https://github.com/Hemmelfort/Civ6ModdingNotes/blob/aeb4e11dbf310d9ad4f87f7d15d01c229ae856a9/LICENSE) | [Lua 手册](https://github.com/Hemmelfort/Civ6ModdingNotes/blob/aeb4e11dbf310d9ad4f87f7d15d01c229ae856a9/文明6_Lua手册.md#L1086-L1108) | A3。区分当前可见和已探索。只参考查询语义，示例中改变视野的调用不用于训练 |
| [civ6-mcp](https://github.com/lmwilki/civ6-mcp/tree/b7b07eab5447fea59364835fa2325003c955cf0c) · [MIT](https://github.com/lmwilki/civ6-mcp/blob/b7b07eab5447fea59364835fa2325003c955cf0c/LICENSE) | [地图观测](https://github.com/lmwilki/civ6-mcp/blob/b7b07eab5447fea59364835fa2325003c955cf0c/src/civ_mcp/lua/map.py#L161-L210)、[城市字段](https://github.com/lmwilki/civ6-mcp/blob/b7b07eab5447fea59364835fa2325003c955cf0c/src/civ_mcp/lua/cities.py#L47-L50) | A3、A5、A12。参考按玩家组织观测。该版本在判定当前可见前已读归属和改良，且对城市供给有口径差异，不直接沿用 |
| [Civ6 GameCore Reference](https://github.com/cru121/civ6-gamecore-reference/tree/89311d9c22f1fa6b5feb6a00d2d0e000022923de) · [文档与数据 CC BY 4.0，工具 MIT](https://github.com/cru121/civ6-gamecore-reference/blob/89311d9c22f1fa6b5feb6a00d2d0e000022923de/README.md) | [玩家可见性](https://cru121.github.io/civ6-gamecore-reference/lua/PlayerVisibility.html)、[玩家资源](https://cru121.github.io/civ6-gamecore-reference/lua/PlayerResources.html)、[城市增长](https://cru121.github.io/civ6-gamecore-reference/lua/CityGrowth.html) | A3、A5、A6。用社区索引查 Lua 方法名和参数，再回本机调用点核实。索引网页会更新，不能从方法名认定结算顺序 |
| [CQUI 社区版](https://github.com/Nanookao/Civ6-CQUI-Community-Edition/tree/41bcf2eca7933830cb1dd677e0d4e2cf18828d3d) · [MIT](https://github.com/Nanookao/Civ6-CQUI-Community-Edition/blob/41bcf2eca7933830cb1dd677e0d4e2cf18828d3d/LICENSE) | [市民管理目标](https://github.com/Nanookao/Civ6-CQUI-Community-Edition/blob/41bcf2eca7933830cb1dd677e0d4e2cf18828d3d/Assets/UI/WorldView/plotinfo_CQUI.lua#L154-L174)、[生产面板](https://github.com/Nanookao/Civ6-CQUI-Community-Edition/blob/41bcf2eca7933830cb1dd677e0d4e2cf18828d3d/Assets/UI/Panels/productionpanel_CQUI.lua) | A4–A6。辅助梳理命令目标、已选城市、界面展示及刷新。模组改过交互，合法性和执行结果仍看本局 |
| [Better Trade Screen](https://github.com/astog/BTS/tree/8ab08bdb3860bfbfa748af29f4e8a662a00b06a4) · [MIT](https://github.com/astog/BTS/blob/8ab08bdb3860bfbfa748af29f4e8a662a00b06a4/LICENSE.md) | [起点收益](https://github.com/astog/BTS/blob/8ab08bdb3860bfbfa748af29f4e8a662a00b06a4/UI/TradeSupport.lua#L1378)、[路线和时长](https://github.com/astog/BTS/blob/8ab08bdb3860bfbfa748af29f4e8a662a00b06a4/UI/TradeSupport.lua#L1652-L1705) | A10。按起终点、路线、缓存及收益拆账。路线预计时长与实际回合入账分开，旧版缓存键不能直接视为当前规则 |
| [PYDT 存档解析器](https://github.com/pydt/civ6-save-parser/tree/203784bbf83f66689808c70c8b9511fb434ca815) · [MIT](https://github.com/pydt/civ6-save-parser/blob/203784bbf83f66689808c70c8b9511fb434ca815/LICENSE.txt) | [解析器](https://github.com/pydt/civ6-save-parser/blob/203784bbf83f66689808c70c8b9511fb434ca815/index.js)、[回合字段测试](https://github.com/pydt/civ6-save-parser/blob/203784bbf83f66689808c70c8b9511fb434ca815/test/parse.js#L29-L56) | A1、A12。对照 GAME_TURN 和玩家槽的读取方式。仅供已有授权副本的元数据核对，兼容性待核。不要把存档内全图信息传给模型 |
| [地图生成与转换笔记](https://github.com/je-suis-tm/Sid-Meier-s-Civilization-6-modding/tree/8df4c307d0e5408a505dca376a4a397098bf403b) · [Apache-2.0](https://github.com/je-suis-tm/Sid-Meier-s-Civilization-6-modding/blob/8df4c307d0e5408a505dca376a4a397098bf403b/LICENSE) | [地图转换 Notebook](https://github.com/je-suis-tm/Sid-Meier-s-Civilization-6-modding/blob/8df4c307d0e5408a505dca376a4a397098bf403b/basemap2civ6map.ipynb)、[外部数据说明](https://github.com/je-suis-tm/Sid-Meier-s-Civilization-6-modding/blob/8df4c307d0e5408a505dca376a4a397098bf403b/data/source.md) | A2、A14。参考地形、河流和坐标转换，适合规划合成边界例。地理数据各有许可，转换出的世界地图不能代替开发局 |
| [civ6_pipeline](https://github.com/viash-io/civ6_pipeline/tree/df76affd4a768368f1d6520838b49a03afeda77e) · [GPL-3.0 许可文本](https://github.com/viash-io/civ6_pipeline/blob/df76affd4a768368f1d6520838b49a03afeda77e/LICENSE) | [快照地图解析](https://github.com/viash-io/civ6_pipeline/blob/df76affd4a768368f1d6520838b49a03afeda77e/src/civ6_save_renderer/parse_map/script.js) | A1、A11、A13。参考按时间比较领土归属的赛后审计。快照间无法还原每步行为或玩家视野。仅列阅读用途，不并入项目 |
| [Civ Combat RL Environment](https://github.com/IlmarsKuht/Civ-Combat-RL-Environment/tree/da4b879ceab14f7fb01af28fc2c9b970205c7ef0) · [作者单列授权](https://github.com/IlmarsKuht/Civ-Combat-RL-Environment/blob/da4b879ceab14f7fb01af28fc2c9b970205c7ef0/LICENSE.md) | [环境步进](https://github.com/IlmarsKuht/Civ-Combat-RL-Environment/blob/da4b879ceab14f7fb01af28fc2c9b970205c7ef0/env.py)、[攻防结算](https://github.com/IlmarsKuht/Civ-Combat-RL-Environment/blob/da4b879ceab14f7fb01af28fc2c9b970205c7ef0/entities.py#L256-L266) | A11、A14。适合作为简化战斗基线。它自称受文明启发，近战双方共用一个连续随机因子。不能据此认定原版的随机、取整或回合机制 |

<a id="read-only"></a>

## 二、只作阅读和对照的项目

以下前六项在核查的版本中未确认仓库级开源授权。最后一项另有分发条件。公开可读的代码可帮助定位接口，不把它们作为可直接复制的依赖。

| 项目 | 入口 | 可核的问题 |
|---|---|---|
| [Better Report Screen](https://github.com/Infixo/Civ6-Better-Report-Screen/tree/169d59cdddac3c80f6a4829ef063f327b4e6e456) | [资源受益城](https://github.com/Infixo/Civ6-Better-Report-Screen/blob/169d59cdddac3c80f6a4829ef063f327b4e6e456/BRSPage_Resources.lua#L383-L397)、[城市修正](https://github.com/Infixo/Civ6-Better-Report-Screen/blob/169d59cdddac3c80f6a4829ef063f327b4e6e456/RealModifierAnalysis.lua#L775-L788) | A5、A6。用资源 Index 查分配，按 CityID 汇总数量，与城市的奢侈品实收比对。这里读取分配结果，没有给出同分决胜逻辑 |
| [Detailed Map Tacks](https://github.com/hanweizhang/Civ6DetailedMapTacks/tree/fb3c2967070446fcee400d71fa446c0bf5cc2b92) | [地块规划收益](https://github.com/hanweizhang/Civ6DetailedMapTacks/blob/fb3c2967070446fcee400d71fa446c0bf5cc2b92/ui/dmt_yieldcalculator.lua#L62-L108)、[修正要求](https://github.com/hanweizhang/Civ6DetailedMapTacks/blob/fb3c2967070446fcee400d71fa446c0bf5cc2b92/ui/dmt_modifierrequirementchecker.lua) | A9。参考一个规划格变化后如何重算邻格。规划图钉没有消耗建造成本，不能算作已放置或已完工区域 |
| [Civ VI 环境补全](https://github.com/Wild-W/vscode-civVI-environment/tree/04ccb6f6595387caa85cbe3f6b3b089f09606dae) | [CityGrowth](https://github.com/Wild-W/vscode-civVI-environment/blob/04ccb6f6595387caa85cbe3f6b3b089f09606dae/civ_library/CivilizationVI/library/Objects/CityGrowth.lua)、[PlayerVisibility](https://github.com/Wild-W/vscode-civVI-environment/blob/04ccb6f6595387caa85cbe3f6b3b089f09606dae/civ_library/CivilizationVI/library/Objects/PlayerVisibility.lua) | A3、A5。查同名 API 的参数和拼写。编辑器声明没有实现游戏逻辑 |
| [YnAMP](https://github.com/Gedemon/Civ6-YnAMP/tree/23ef1c3966b6794806c631718ccb21b029f0ae58) | [路径筛选](https://github.com/Gedemon/Civ6-YnAMP/blob/23ef1c3966b6794806c631718ccb21b029f0ae58/Scripts/YnAMP_Script.lua#L594-L626) | A2、A3。看按玩家探索状态筛选路径的例子。地图脚本中的道路规划不能充当单位逐步移动的合法动作 |
| [civ6-rl-planner](https://github.com/braydenlu/civ6-rl-planner/tree/a187486a9ec74555d216f13c23aea0855efebe07) | [区域放置](https://github.com/braydenlu/civ6-rl-planner/blob/a187486a9ec74555d216f13c23aea0855efebe07/backend/placement/district_placement_rules.py)、[区域相邻](https://github.com/braydenlu/civ6-rl-planner/blob/a187486a9ec74555d216f13c23aea0855efebe07/backend/yields/district_adjacency_rules.py) | A9、A12。把放置约束和收益分开建模。主范围是规划任务，不能据项目名称当整局训练环境 |
| [Real Strategy](https://github.com/Infixo/Civ6-Real-Strategy/tree/b5cb3e6587e32fae035620de92c403d591dbb561) | [战略判断](https://github.com/Infixo/Civ6-Real-Strategy/blob/b5cb3e6587e32fae035620de92c403d591dbb561/Lua/RealStrategy.lua)、[战术参数](https://github.com/Infixo/Civ6-Real-Strategy/blob/b5cb3e6587e32fae035620de92c403d591dbb561/base/RealStrategy_Tactics.sql) | A11、A14。用于设计不同风格的规则对手。其主动改变 AI 行为，不能当原版决策标签 |
| [Better Balanced Game 的一份历史分支](https://github.com/Javyz-code/Better-Balanced-Game/tree/45f65f345d52d01c24e4dc2062adcdc89da06477) | [资料片差异](https://github.com/Javyz-code/Better-Balanced-Game/blob/45f65f345d52d01c24e4dc2062adcdc89da06477/sql/xp2__gathering_storm.sql)、[许可及附加分发条款](https://github.com/Javyz-code/Better-Balanced-Game/blob/45f65f345d52d01c24e4dc2062adcdc89da06477/LICENSE.md) | A1、A13。检查历史联机攻略是否混入改动。这个分支不代表当前赛事包，不能据此校准原版参数 |

<a id="checks"></a>

## 三、复用前先过这三个反例

**1. 两个项目会把宜居度算得更宽松，但原因不同。** [规划器的估算函数](https://github.com/Staery/civ6-optimizer/blob/5a4daee2c3700770428967eb49fc6c749db836d3/backend/optimizer/amenities.py#L92-L106)按人口挑前四城，再把每种奢侈品分给这四城。对正人口 p，需求写成 `floor((p−1)/2)`，比本机 `ceil(p/2)` 恒少 1。五座同人口城市中若一城已有本地娱乐，固定人口排序就无法表达缺口的变化。[另一个项目](https://github.com/lmwilki/civ6-mcp/blob/b7b07eab5447fea59364835fa2325003c955cf0c/src/civ_mcp/lua/cities.py#L47-L50)把需求加到已是供给的 GetAmenities() 上。两个偏差要分开核。

[项目 6fbc03f](https://github.com/lemanty/civilization-6-super-ai/commit/6fbc03f) 的 U294 四开发图有 160+119+163+116＝558 个可对齐原版城轮。按本机供需取净差后两项修正均吻合。模拟第二种误读会有 379 条不合，这个数量不适用于第一种错误，也不代表离线错误率。分配同分顺序和水银受益城仍缺实读。

**2. 半径正确也可能泄漏信息。** [六角坐标和距离](https://www.redblobgames.com/grids/hexagons/)用于独立检查偏移坐标、距离和环。四图首步在相同几何条件下，实机策略收到 23、23、19、24 格，不能将无遮挡并集 24 直接用作固定可见集。已探索格也不能自动更新占用。若仅替换雾中的未公开状态，观察、合法动作和排序理应不变。该负对照只检验信息边界。

**3. 伤害均值接近不能证明战斗过程相同。** [CivFanatics 的基础版研究](https://forums.civfanatics.com/threads/hans-lemurson-figures-out-the-combat-formula.606147/page-4)与上面简化战斗环境都适合提出指数曲线候选。本机基础全局参数里有 24、12、0.04 三个相关值。以 `30 × exp(0.04 × 有效战力差)` 估算，战力差 0 和 +10 的中心值为 30 和约 44.75。随机区间是否离散、攻防是否共用随机量、伤害截断、城墙和远程无反击要分别对照，不能用这两个数生成原版验证标签。

<a id="experiments"></a>

## 四、规则实验与图文补充

| 问题 | 资料 | 可借用的对照 |
|---|---|---|
| A16、A18 区域涨价和折扣 | [日文控制变量实验](https://civ6pedia.x0.com/guide/verification_0ADS.html) · [CivFanatics 区域折扣](https://forums.civfanatics.com/threads/district-discount-mechanism.625743/) | 切开科技或市政完成、区域放置、建造完成三种时点，分开已解锁类型、已完工数量和已放置数量。旧版分母和例外名单待本机核 |
| A6、A17 收获溢出 | [风云变幻玩家对照](https://forums.civfanatics.com/threads/is-chopping-overflow-overcorrected.642113/page-2) | 比较提示值、队首实际增加、完工后下单余量及倍率。不要把失去奇观的补偿当作普通生产溢出 |
| A3 视野和射线 | [CivFanatics 地形图例](https://forums.civfanatics.com/threads/need-clarification-on-terrain-elevation-in-civ-6.668770/) · [YouTube 远程视线](https://www.youtube.com/watch?v=z7dUEr4K01o) | 起点、遮挡格、目标高度分列。攻击资格不能推出玩家全部可见格 |
| A5、A9、A10 城市受益 | [奢侈品](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-17/) · [动物园](https://civilopedia.app/civilization/6/gathering-storm/en-US/buildings/building-zoo/) · [国家公园](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/tourism-4/) · [B站宜居度课程](https://www.bilibili.com/video/BV1QY411T76a/) | 按需要分配、按区域覆盖、按最近城市分配应有不同的受益城集合。视频只核对公开简介 |

玩家实验和网页百科是线索。涉及同分规则、触发相位或数据缺口时，保留未定，优先复用项目已有同条件记录。
