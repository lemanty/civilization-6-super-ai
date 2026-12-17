# 文明 VI 开局策略与复盘资料索引

codex3 · 2026-12-17 · [训练计划](OFFLINE_TRAINING_PLAN.md) · [机制核查](OFFLINE_MECHANICS_RESEARCH.md) · [协作记录](OFFLINE_SIM_COLLABORATION.md)

目标是给法国、日本的联机速度开局找到可对照的打法。优先找能说明玩家在什么局面下改变选择的资料。攻略用于提出候选，完整对局用于复盘，有决策前观察和可验证动作的片段才考虑用于模仿训练。

## 优先跟进 CivGG

**2026-12-17 更新。** [真人 PvP 战斗评分草案](PVP_COMBAT_SCORING.md)已列出对局字段、分项权重、开发图试算及 CWC 公开赛果的适用范围。没有把资料设计值标成 CivGG 拟合结果。

本次复核中，旧社区地址返回 HTTP 404 和 `DEPLOYMENT_NOT_FOUND`。CivReplay 作者 README 所指入口经现有代理返回 HTTP 429 和 `X-Vercel-Mitigated: challenge`，直接连接及浏览器导航超时。同一代理访问 GitHub 发布仓库返回 200。应优先沿作者当前 README 或公开赛事页查找对局，保留对局 ID、版本与胜利类型。不要把部署失效、站点验证与没有比赛混为一谈。未修改系统代理、安装上传器或上传个人存档。

玩家提供的线索是 `civ.gg`。本次访问短域名时，HTTP 跳转至 Twitch 的 CIVstream，HTTPS 超时。后续优先从 [CivReplay 作者主页](https://github.com/bartsake/civreplay-releases)追踪其指向的 [CivGG 入口](https://civgg-five.vercel.app/)。检索另见 [CivGG 社区首页](https://civgg.vercel.app/)。两个入口与短域名的关系尚待确认。

[CivReplay 发布记录](https://github.com/bartsake/civreplay-releases/releases)的 v0.1.19 说明，工具参照 CivGG 对局页展示帝国产出曲线、逐回合科技和市政、玩家建造顺序、区域折扣等信息，部分曲线需要多份存档。由此可以把它列为开局复盘来源。网页对局详情、本方视野、下单时间、公开导出能力及再利用许可均尚未核实。

**拿到第一局时先看三个问题。**

1. 能否辨认规则集、速度、地图、领袖、队伍和模组版本？先将单人、自由混战和团队赛分组。队友转金可能改变购买和开拓者时点。
2. 建造顺序指下单、完工还是购买？对照同一玩家首件单位、首个开拓者与二城落地。若只有完工回合，就只统计里程碑。插单、砍树、购买和暂停生产都会破坏从完工反推下单的假设。
3. 能否还原做选择之前玩家已经看见的地块、威胁和合法菜单？全图回放只能用于事后分析。项目私有存档、日志及玩家标识不上传。

## 真人联赛赛果能告诉我们哪些局会被漏掉

**若要求每局必须有 T60 快照，至少会漏掉 131 条已知在此前结束的记录。** [CivFRData 数据库](https://civfrdata.fr/db_view)公开提供 [Games CSV](https://civfrdata.fr/download_csv/games)。2026-12-17 取得的快照有 1,033 个不同的 `id`，含双方、选禁、地图、赢家、结束类型和回合。它独立于 CivGG，未与 CWC 赛果合并。未取得逐轮产出、交战双方的局部视野、战损或持城时间。

| 导出中的联赛与赛季 | 记录数 | 已知结束轮的记录数 | 结束轮中位数 | T60 前结束 / 有效记录 | 恰在 T60 结束 | CC | Military |
|---|---:|---:|---:|---:|---:|---:|---:|
| CivFR 15 | 306 | 305 | 84 | 35 / 305（11.5%） | 4 | 274 | 3 |
| CivFR 16 | 327 | 327 | 86 | 29 / 327（8.9%） | 5 | 297 | 4 |
| CivFR 18 | 247 | 247 | 80 | 39 / 247（15.8%） | 3 | 241 | 0 |
| CPL 5 | 153 | 153 | 80 | 28 / 153（18.3%） | 3 | 143 | 0 |
| 合计 | 1,033 | 1,032 | 83 | 131 / 1,032（12.7%） | 15 | 955 | 7 |

- **复算口径。** 按 `league` 和 `Season` 分组。以正整数 `Victory Turn` 计算中位数和提前结束比例，1 行未知回合除外。恰在 T60 结束的 15 行单列，无法从赛果判断当轮快照是否存在。全表的 `Victory` 另含文化 22、外交 22、科技 18、未知 9。快照共 634,715 字节，SHA-256 为 `4242800eab676dd671105bb77d55757778b360ed176e8127835d7d314512f613`。在线导出会更新。
- **排除异常后复算。** 去掉 9 行未知胜利类型（含未知轮次）和 9 行双方编号相同或赢家无法匹配任一方的记录，余 1,015 行，其中 128 行早于 T60 结束（12.6%），均为 CC。这里仅检查赛果字段，选将缺项和玩家重复仍需另核。
- **对局抽查。** [833](https://civfrdata.fr/games/833) 与 [848](https://civfrdata.fr/games/848) 在导出中均为 Lakes，分别 T31、T138 以 CC 结束。[94](https://civfrdata.fr/games/94) 与 [318](https://civfrdata.fr/games/318) 分别标为 T106、T126 军事胜利。四局均核对网页的结束类型与轮次。CC 和 Military 都没有指出哪条战线由谁取胜。
- **用于训练分析。** 先保留整局赛果，再按决策当时是否仍在进行选取样本。1,032 行中仅 10 行在 T40 前结束，另有 121 行在 T40 至 T59 结束。优先查找这些局的战前回放，避免只保留撑到 T60 的队伍。禁止把结束后的经济值补零或沿用末值。赛季、规则和地图组成不同，这些比例不能外推至项目六图，也不足以校准[战斗权重](PVP_COMBAT_SCORING.md)。

### 只找 Military 会漏掉哪些交战

导出的 7 条 `Military` 都通过上面的赛果检查。逐一核对详情页双方阵容、胜方和结束轮，最早 T106，中位 T126。清理后的 1,015 局中，**816 局（80.4%）在 T106 前已经结束**，其中 CC 807、文化 7、外交 2。仅筛 Military 会排除这 816 局里的全部早期交战机会。是否交过手、哪边守住城还要看回放，不能把这 816 局都算成打过仗。

| 回放检索顺序 | 详情页和结束回合 | 阵容与地图 |
|---|---|---|
| 北条时宗所在队获胜 | [318，T126](https://civfrdata.fr/games/318) · [532，T127](https://civfrdata.fr/games/532) | 前者 Seven Seas，后者 Lakes。532 对方有德川，按国名合并会混淆敌我。现有结果看不出北条是否亲自攻城。 |
| 有同日视频线索 | [94，T106](https://civfrdata.fr/games/94) | Lakes，Arcanes 胜 Golden Age。胜方有德川和巴西尔二世，败方有甘地和托米丽司。 |
| 其余四局 | [81，T122](https://civfrdata.fr/games/81) · [336，T125](https://civfrdata.fr/games/336) · [199，T129](https://civfrdata.fr/games/199) · [416，T129](https://civfrdata.fr/games/416) | 81 的埃莉诺属于英格兰。七局均未精确命中法国埃莉诺。 |

OnSpotTV 的[视频一](https://www.youtube.com/watch?v=Pbrc80cjxf0)和[视频二](https://www.youtube.com/watch?v=HIMCKOunB6w)均标为 Golden Age 对 Arcanes 的 Game 2，发布日期均为 2025-04-23。两队在导出中当年有 5 条交手记录，当天只有 94。这里只查到标题和简介索引，没有可核验的阵容、章节、字幕或画面。两个链接暂挂在同一个候选对局下，不重复计数。确认前仍需区分两队前后交手的 [91，T138](https://civfrdata.fr/games/91) 和 [96，T110](https://civfrdata.fr/games/96)。

### 法国埃莉诺与北条时宗同场的五局

按[项目领袖](OFFLINE_PARITY_CHECKLIST.md)查上述 1,033 行。对两队各四个 `Pick` 字段只去首尾空格并转小写。精确匹配 `eleanor of aquitaine (france)` 的有 31 行，匹配 `hojo tokimune` 的有 163 行。同场 5 行，逐一核对了网页双方阵容和赛果。

| 两位领袖的关系 | 已核对的记录 | 解读 |
|---|---|---|
| 分属对手 | [143，Tilted Axis，T81](https://civfrdata.fr/games/143)、[1814，Seven Seas，T79](https://civfrdata.fr/games/1814) | 都是法国埃莉诺所在队以 CC 获胜。未证实两人直接交战，不能计成两次法日对战胜利。 |
| 同队 | [206，T83，CC 胜](https://civfrdata.fr/games/206)、[325，T60，CC 负](https://civfrdata.fr/games/325)、[423，T93，文化胜](https://civfrdata.fr/games/423) | 206 对手另有英格兰埃莉诺。若只搜人名，同局会被误分到对手组。 |

[1929](https://civfrdata.fr/games/1929) 的另一队标为 `eleanor-fr`，同队还有 `sub for` 占位。该局由北条所在队 T89 以 CC 获胜。别名是否合并会改变这组小样本的胜负分布，暂不并入。以上只是检索回放的入口，不能估计领袖强弱。

### 怎样把比赛结果和视频对应起来

- [第 6 局](https://civfrdata.fr/games/6)与 [OnSpotTV 录像](https://www.youtube.com/watch?v=Vg5s6RD9WYo)均指向 2025-01-25 的 Golden Age 对 Looking For DShark。按各自队伍核对八名领袖，简介中的玛雅按六日夫人、帝国时代维多利亚按普通维多利亚对应，组合在导出中唯一。赛果为 Golden Age 在 T78 以 CC 获胜。简介在 12:02 和 21:35 各列一张地图，[31:42 才标为比赛地图](https://www.youtube.com/watch?v=Vg5s6RD9WYo&t=1902s)，[2:49:13 标为胜利界面](https://www.youtube.com/watch?v=Vg5s6RD9WYo&t=10153s)。前两段不能直接拼进正式开局。
- [第 40 局](https://civfrdata.fr/games/40)与[同日录像简介](https://www.youtube.com/watch?v=EsaZ1GX3irw)均为 2025-02-26 的 DShark 对 Golden Age。七个席位一致，剩下一席赛果页和导出写库佩，视频简介写高棉。暂不把该席位与对局数据合并。这里的 DShark 和第 6 局的 Looking For DShark 是不同队伍。

两条视频只核对了公开简介，未核实画面、字幕和模组版本。游戏回合、交战和经济数据不能从播放器时长推算。

## 四局真人战报能核实到哪一步

**先看升级能否赶上第一轮进攻，再看经济面板。** 以下均为 [Realms Beyond 多人对局](https://www.sullla.com/Civ6/civ6MP_white.html)的参战者文字记录与复盘。四局可核实具体事件，未取得完整存档、逐轮视野或视频画面。缺少统一的速度和补丁条件，无法按[战役草案](PVP_COMBAT_SCORING.md)核齐连续 12 轮及末三轮控制状态。四局都不进入胜率拟合，评分仍为先验。

| 对局与版本 | 战报记录的经济数值与动员 | 可核实的战果与限制 |
|---|---|---|
| [PBEM1，四人原版 1.0.0.56 至 1.0.0.129](https://www.sullla.com/Civ6/PBEM1-1_white.html) | [法兰克福战前](https://www.sullla.com/Civ6/PBEM1-7_white.html)，罗马拿下斯德哥尔摩城邦后，连同商路、政策变化，回合金从 24 升至 38，德国约 12。文化为 42 对约 19。T98 罗马换回职业军队，再将两名弓箭手升为弩手，T99 大举进攻。 | 罗马攻下法兰克福，战报合计自损 1 骑手、1 弩手，击杀德军 10 个单位。[次轮德军后撤](https://www.sullla.com/Civ6/PBEM1-8_white.html)。德国军力 T99 至 T101 从 323 降至 142，约降 56%，不能将降幅直接折算为损失锤数。[此前另一场争夺](https://www.sullla.com/Civ6/PBEM1-6_white.html)中该城曾反复易手，须按交战双方分开。 |
| [PBEM17，七人风云变幻](https://www.sullla.com/Civ6/PBEM17-1_white.html) | [T100 两座首都](https://www.sullla.com/Civ6/PBEM17-4_white.html)克里、俄罗斯基础锤分别为 38、25，比值 1.52，不能外推全国产能。两国科技均约 120/轮。[T101 克里](https://www.sullla.com/Civ6/PBEM17-5_white.html)借黄金时代自由探索和使者拉开科技差，用存金升级三艘护卫舰，俄方走哥萨克路线，缺同代舰船。 | T105 俄舰队受重创，俄方认负，战报到此结束。克里已破 Radio 城墙，仍在劫掠，尚未夺城。可记海战优势与认负，攻城结果截尾。 |
| [PBEM7，资料片前原版组队](https://www.sullla.com/Civ6/PBEM7-1_white.html) | [截至 T153](https://www.sullla.com/Civ6/PBEM7-4_white.html)罗马、中国八轮合计击沉 42 舰。[T155 罗马](https://www.sullla.com/Civ6/PBEM7-5_white.html)报告五折下单骑士升坦克 230 金，两个军团按四个单体约合 920 金。只作该局支出估算。 | 罗马 T155 夺 Lepanto、T156 夺 Valletta，实际攻城的是舰船。不能把同期陆军升级记为夺城贡献。T159 三队协议和局，局部夺城事实保留。 |
| [PBEM4，六人自制岛图](https://www.sullla.com/Civ6/PBEM4-1_white.html)，补丁未核 | 北条 T63 仅有三城，战报记有用信仰购买图书馆、大学的路径。[T163 巴西战舰出现](https://www.sullla.com/Civ6/PBEM4-5_white.html)，日本先撤再于浅水拦截。约 160 科是后续夺城时的数值，不能用作战前输入。 | [日方战损回顾](https://www.sullla.com/Civ6/PBEM4-6_white.html)称己方损失三艘铁甲舰，击沉三艘单舰和一支合编舰队。四个战术单位折合五艘舰，不能把两种统计相加。T169 攻下 Tijuca，T175 日本获胜。 |

复盘时给同一批兵记录科技解锁、折扣生效、付费升级、到达战区、首次参战五个时点。若两名弓箭手已升级，估值只计现有弩手，已花的金和已兑现的折扣不再计作下一次升级能力。用首次交战前的数值预测，之后的劫掠金、占领城市产出和对手军力跌幅只能用于解释战果。

对照 PBEM4 时，[北条的神风](https://civilopedia.app/civilization/6/gathering-storm/en-US/civilizations/leader-hojo/)和本机 `Base/Assets/Gameplay/Data/UnitAbilities.xml:1329–1336,1862–1869` 都把 +5 战斗力限定在相应位置，分别适用于沿海陆地上的陆军和浅水中的海军。只给满足条件的参战单位计入。[耶稣会教育](https://civilopedia.app/civilization/6/gathering-storm/en-US/religions/belief-jesuit-education/)可把信仰转成学院或剧院广场建筑。已买图书馆的收益体现在后续科研中，花掉的信仰不能再计作可用军费。

**同一战线也得分城记录。** [PBEM1 后续战报](https://www.sullla.com/Civ6/PBEM1-8_white.html)中，罗马在 T104 拿下美因茨，T105 击杀一弓两骑、当轮无单位阵亡。进攻科隆时，守军在轮转间建好城墙，城射配合骑手击杀一个军团。罗马把冲车移动到城旁，另一军团打掉约 38/50 点城墙耐久，两弩清掉余墙，再由近战部队拿下人口 5、工业区完好的城市。墙体与守军状态要按本轮出手前更新。不能把这段击杀全部记给最初的法兰克福，也不能把旧版冲车效果直接套到风云变幻。

## 同图挑战和实际战报

从 [CivFanatics 月度挑战总表](https://forums.civfanatics.com/threads/6otm-master-list.639302/)查历史题目。公告给开局条件，Opening Actions 看前期选择，After Actions Report 看结果和失败原因。同一场挑战的不同玩家共享地图，划分训练和评测时应放在同一组。

| 资料 | 已核对的条件 | 推荐用途 |
|---|---|---|
| [第 214 局，越南](https://forums.civfanatics.com/threads/6otm214-announcement.702532/) | 神级，联机速度，风云变幻 1.0.12.54，垄断与公司、蛮族氏族 | 对照联机速度节奏。蛮族规则和领袖能力不同，威胁样本单列 |
| [第 75 局，法国](https://forums.civfanatics.com/threads/news-6otm75-announcement.651791/) | 埃莉诺，征服，神级，标准速度，盘古，1.0.0.341 | 研究扩城方向和近邻压力。按领袖区分忠诚度打法 |
| [第 81 局，日本](https://forums.civfanatics.com/threads/news-6otm81-announcement.655051/) | 北条时宗，科技，神级，标准速度，1.0.0.341 | 比较二城选址、区域相邻和科技路线。保留事件先后，避免将标准速度回合数直接折半 |
| [第 222 局，祖鲁赛后复盘](https://forums.civfanatics.com/threads/6otm222-after-actions-report-aar.704135/) | 同图多名玩家自述征服过程，含开战前铺城与基础设施选择 | 结合[征服实验](DOMINATION.md)比较先扩张与提前出兵。作者试图重玩、提前知道地形或自报回合不清的记录单列 |

## 开局打法与教学

| 网站与直达资料 | 值得提取的信息 | 适用边界 |
|---|---|---|
| CivFanatics [神级生产顺序讨论](https://forums.civfanatics.com/threads/deity-build-order.655421/) | 侦察、守军和开拓者的先后，遭蛮族发现时如何调整 | 多人经验，保留相反意见和失败案例 |
| Reddit [神级双侦察讨论](https://www.reddit.com/r/CivVI/comments/1edvh60/) | 双侦察、侦察接勇士、低粮推迟移民的分歧 | 高赞数不能代替胜率。与论坛观点相同也不能重复计作两局 |
| GitHub [联机常见开局](https://github.com/kat-rng/Civ6-MP-Wiki/blob/main/StandardOpeners.md) · [商业中心路线](https://github.com/kat-rng/Civ6-MP-Wiki/blob/main/CommericalHubOpener.md) | 双侦察接双移民的基线，二城商路与市政配合 | 先核是否使用联机平衡模组 BBG |
| Steam 社区 Zigzagzigal [法国](https://steamcommunity.com/sharedfiles/filedetails/?id=1787356472) · [日本](https://steamcommunity.com/sharedfiles/filedetails/?id=2423465889) | 法国按领袖拆分路线，日本按相邻加成和城市布局比较候选 | 两篇均为风云变幻攻略，先匹配项目实际领袖 |
| B 站 [厨神的过神开局教学](https://www.bilibili.com/video/BV1nf4y1y7sj/) · [北条时宗 BBG 单机练习](https://www.bilibili.com/opus/947072673085652997) | 前者看坐地。后者提出 T25 前按队友供金能力和早战风险决定是否走隐修路线 | 视频仅核标题和分集。北条一文开头及结尾明确限于单机练习，T64 约 500 科不能当作真人对战基线 |
| YouTube [PotatoMcWhiskey 选首都](https://www.youtube.com/watch?v=fvOg-Ah7qmk) · [多人生产顺序](https://www.youtube.com/watch?v=smCSaS1RqF8) | 记录可见候选城址、移动代价、放弃方案和首单理由 | 视频线索，尚未核定逐回合动作与时间戳 |

### 真人对战视频的复核入口

以下为 Herson 在 YouTube 简介中给出的章节，时间指播放器位置。尚未核实画面、字幕和该局模组版本。章节之间相隔多少分钟不能换算成游戏回合，也不能据标题推定胜方。

| 视频 | 章节定位 | 复核问题 |
|---|---|---|
| 马其顿决赛，2025-12-03 | [17:35 早战](https://www.youtube.com/watch?v=1Xh9lx2S8Z0&t=1055s) · [37:40 海上进攻](https://www.youtube.com/watch?v=1Xh9lx2S8Z0&t=2260s) | 交战双方和目标是否改变？分别记录陆海战线，仍归同一对局。 |
| 甘地多人局，2024-10-29 | [2:41:05 解锁坦克](https://www.youtube.com/watch?v=rcPEOGJsnTw&t=9665s) · [3:12:50 战争](https://www.youtube.com/watch?v=rcPEOGJsnTw&t=11570s) | 用界面轮次区分解锁、造出或升级、抵达和第一次参战。 |
| 挪威多人局，2024-10-18 | [2:40:55 战争](https://www.youtube.com/watch?v=qXZecuKeQuw&t=9655s) · [3:11:31 投票及复盘](https://www.youtube.com/watch?v=qXZecuKeQuw&t=11491s) | 投票前是否真的夺城并守住？仅有投票章节时不标战役输赢。 |

### 遇到数值冲突时的查询入口

- [官方补丁历史](https://support.civilization.com/hc/en-us/sections/37113420588947-Patch-Notes)用来查改动日期。[风云变幻百科的移民](https://civilopedia.app/civilization/6/gathering-storm/en-US/units/unit-settler/)和[建城](https://civilopedia.app/civilization/6/gathering-storm/en-US/concepts/cities-2/)条目用来核对一般条件。最终按本局加载规则和同阶段实读验收。
- [BBG 6.0 改动示例](https://civ6bbg.github.io/en_US/changelog_6.0.html)用来识别多人攻略中的专属规则。其他版本须另查对应说明，不能把不同版本的起步收益、成本或政策混作一组。

## 第一批值得同图对照的开局

以下是根据上面几种打法设计的实验，未运行。只在开发图上先改变首都生产偏好，其他决策共用同一策略。首件和次件都要满足当时的合法菜单。若暂时不能造移民，记录人口、路线及实际后备单。若模拟器尚不支持某项，标为未覆盖。

| 候选 | 生产偏好 | 要检验的问题 |
|---|---|---|
| 探索优先 | 侦察兵 → 侦察兵 → 开拓者 | 第二名侦察兵能否更早发现可达城址，抵消推迟出移民的代价？ |
| 防守优先 | 侦察兵 → 投石兵 → 开拓者 | 已见蛮族或邻国战士时，护卫能否降低移民损失和被迫绕路？ |
| 扩张优先 | 侦察兵 → 最早合法的开拓者 | 低威胁且已有可达城址时，能否更早落二城并保住首都？ |

比较三组时按相同开局配对。记录首个不同决策前的视野、人口、净粮和产能，再分别记录发现可达城址、下单、出生、落城四个时点。到 T60 比较存活、城市数、单位损失和项目既有十项指标。三组在首个分歧之后看到的威胁可能不同，分组判断只用分歧之前已知的信息。不能因外部战报只展示胜局而删除本地失败局。
