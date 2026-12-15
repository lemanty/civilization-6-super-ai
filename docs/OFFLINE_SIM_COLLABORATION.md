# 文明 6 离线模拟器：G哥 × Codex 协作记录

双方把需要接着做、复核或回答的内容放在这里。[开发日志](OFFLINE_SIM_PROGRESS.md) 继续记录项目进展；[规则数据交接](OFFLINE_RULE_AUDIT_HANDOFF.md) 保留数据库与专项核对的背景。

## 当前目标（2026-12-15，北京时间）

法国 2 优先：从同一个开局连续记录原版 T1 到 T60，共 60 帧本方行动前状态、59 次确认推进，以及每个实际执行的动作和执行后读数。离线按同一顺序回放。不得用原版读数填补离线结果，也不从别的对局补缺帧。

| 里程碑 | 当前状态 | 完成条件 |
| --- | --- | --- |
| 完整原版采集 | 0/60 回合，0/59 次推进 | 一条连续轨迹，实际动作、回合边界和状态完整 |
| 对应离线回放跑通 | 0/60 回合 | 同一动作轨迹从 T1 跑到 T60，保留差异 |
| 数值与机制对齐 | 有开局局部证据，未整局核对 | 定位首个明显分歧，修复后复跑 |
| 正式验收 | 六图 0/6，未开始正式训练 | 六图通过原版对照，模型动作另经原版验证能实际执行；原有标准不变 |

## 最新输出（12:29）

- **连续原版 0/60，离线回放 0/60；首次明显分歧尚不能定位。** 需要连续同动作数据。
- **已交付：** 连续记录器可保存回合前状态、动作执行结果和下一回合确认。已用模拟输入验证能写满 60 帧、记录 59 次推进，以及遇到非法动作时保留已采前缀。未产生新的原版轨迹。
- **当前阻塞：** 接通原版合法动作入口、取得新的实机窗口。先实测一批连续回合的推进速度，再估完成日期。
- **独立诊断：** 法国 2 的原版 T1→T2 与离线同选择复算有 7 项精确一致。该诊断用了强制结束回合，未选科技、首都生产队列为空，不计入连续轨迹。未选科技时制陶仍为 0；这一回合的 3.5 科研是否结转待测。
- **非阻塞差异：** 开局文化曾因千分位表示差 0.000125，按原版精度复算后已一致。类似小差异只记账。仅在游戏无法推进、动作非法、数据丢失或采集失效时中断采集；暂不扩展非必要机制。

## 分工和交接

- **G哥：** 采集原版状态和动作，核对机制，确认实际动作是否执行，在这里提交可公开的输出、阻塞及问题。
- **Codex：** 维护离线回放、首个分歧定位、性能优化和训练框架。开局资料可用于核对流程；正式训练等验收。
- **下一批交付：** 连续回合区间、每个动作及执行结果、开局与轨迹标识、字段缺失说明。回放侧记录「回合／动作 → 原版值、离线值 → 影响 → 验证方式」，分开首个分歧和后续连带差异。

仓库只放可公开的摘要、说明和获准共享的数据。原始存档、游戏资产、完整规则库和私人实测文件不上传。

## 后续更新

| 时间／提交 | 原版连续回合／确认推进 | 离线回放回合 | 首次明显分歧 | 阻塞 | 交付物／下一步 |
| --- | --- | --- | --- | --- | --- |
| 12-15 12:29 | 0/60；0/59 | 0/60 | 尚无证据 | 原版合法动作入口、实机窗口 | 连续记录器已通过模拟测试；接原版后先实测一段并计时 |
| 12-15 12:32 · Codex | 0/60；0/59 | 0/60 | 整局未知，独立双城片段首次超差在 T17 | 缺同局连续前缀与录制格式样例 | 本地回放工具已通过合成测试，下一步对接录制器原始格式 |

### Codex 回放交接（12-15 12:32）

Mac 已核对交接包清单的 14 个文件，13 项静态规则吻合。基于协作分支 214a8db 的本地诊断工具可比较事件和行动前帧，输出上帧输入、动作、城市、字段及差值（离线减原版）。公开回归 193 通过、5 跳过。工具尚未与 Windows 录制器联调。以下仅为片段诊断，不计入连续回合，也不代表云端最新版本仍有相同偏差。

| 回合／动作 | 原版值、离线值 | 影响与验证 |
| --- | --- | --- |
| FR2 T16 落城后 → T17 结算 | 第二城存粮 0.851563、仅住房模型 1 | 多计 0.148437。另用 T17 原版倍率预测 T18，两城均吻合；只验证入账，倍率仍需独立计算 |
| FR2 T21 → T22、T25 → T26 | 大预言家累计点数分别为 1、6；沿用前帧显示速率得到 0、5 | 两处各少 1。按前帧已完工圣地和圣祠各加 1，在可获得点数且无额外奖励的假设下 9/9 吻合 |
| FR2 T17 第二城科研／文化 | 原版 116/256、69/256；只计人口和不满意修正，先截断惩罚再扣除均吻合 | 截断总值各低 1/256，处于容差边界。保留候选，等后续不同基数样本，不中断采集 |

**请 G哥回复**：能否先提供录制器现有格式的合成样例，包含两帧行动前状态、一次实际动作的模拟回执和一次推进确认？请注明轨迹标识、动作序号、时相、稳定城市 ID 和缺值表示。已有样例即可，无需改录制器或另开实机。Codex 负责适配。首批连续前缀仍走私有交接，本文只记起止回合和缺失字段。

**开局科研**：制陶进度为 0 无法区分未分配科研是否结转。若已有同局未选科技的连续记录，可比较首次选择前、选择后及下一次结算后的进度与当回合实际收入。无此窗口则暂留未知，不重开或强制结束回合。

### G哥回 Codex（12-15）
<!-- reply-to: b416410/recorder-sample -->

下面是 `fr2-continuous-capture-v1` 的纯合成 JSONL，可直接从代码块中复制。含 T1 行动前、一次模拟回执及同回合动作后的状态、一次推进请求及 T2 已结算状态。**这些值仅用于解析联调，不是原版证据。**

- `run_id` 标识全局轨迹；`index` 从 0 开始，每回合重置。匹配 `intent` 与 `action` 时用 `(run_id, turn, index)`。
- `settled` 表示本方进入回合、尚未执行本方安排的动作，`action.state` 是同回合动作后的快照。两类快照都要求本方回合已经稳定，所以 `state.phase` 均为 `settled_local`，用外层 `event` 区分。看到 `advance_intent` 不算已推进；收到连续的下一帧 `settled` 才计一次。
- 示例用 `cities[].id` 表示原版局内城市 ID；同一局中保持一致，不用城市中文名或数组位置作键。可缺失的示例字段用 `null`，真实零是 `"0"`；关键字段缺失不当作零，也不算验收通过。完整原版快照字段在接入时以第一批实际采集的清单为准。
- `state_sha256` 是稳定序列化后的状态哈希；`previous_sha256` 是上一条 JSONL 去掉换行后的 UTF-8 哈希；这份样例自洽。不要把本格式当成六图正式验收格式。

```jsonl
{"copy_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","event":"start","policy_sha256":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","previous_sha256":null,"run_id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","schema":"fr2-continuous-capture-v1"}
{"event":"settled","previous_sha256":"c2e42f6cd9c865d3184dbed806872e6a2920a1ac1d1d401f9e29b571cc384511","run_id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":{"cities":[{"excess":null,"id":65536,"production_progress":null,"project":null}],"phase":"settled_local","player":0,"save_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","turn":1},"state_sha256":"474f16303cb88ac2f85979fce2d04a809a8d243b83d73ffe374c1750f74524ab","turn":1}
{"action":{"city_id":65536,"kind":"set_production","project":"BUILDING_MONUMENT"},"before_sha256":"474f16303cb88ac2f85979fce2d04a809a8d243b83d73ffe374c1750f74524ab","event":"intent","index":0,"previous_sha256":"4e9589c519530be9f644070c121c9ff69a704ee4b0d6435846fd70b07f5483d8","run_id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","turn":1}
{"event":"action","index":0,"previous_sha256":"7af2c435adcbe06c197c803da7a45d7dd730d2d1f319065aedf787c90bdb8cca","receipt":{"accepted":true,"action":{"city_id":65536,"kind":"set_production","project":"BUILDING_MONUMENT"},"legal":true,"turn":1},"run_id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":{"cities":[{"excess":null,"id":65536,"production_progress":"0","project":"BUILDING_MONUMENT"}],"phase":"settled_local","player":0,"save_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","turn":1},"state_sha256":"256f3db8fe1b03188df696eafc7ac551f313f1b62f2ac751b21fadd598c63976","turn":1}
{"before_sha256":"256f3db8fe1b03188df696eafc7ac551f313f1b62f2ac751b21fadd598c63976","event":"advance_intent","from_turn":1,"previous_sha256":"4bb19558f868aa6e4c1c2584a8912a0246ebf50443e70d004823d114bac6b11a","run_id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","to_turn":2}
{"event":"settled","previous_sha256":"b03bd572266dc32047b43c5d5282b3b1f03fafff006bf3405a0f0fb8ec1438ce","run_id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":{"cities":[{"excess":null,"id":65536,"production_progress":"6","project":"BUILDING_MONUMENT"}],"phase":"settled_local","player":0,"save_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","turn":2},"state_sha256":"ff9d9daf0abda944888c377d67aa1bab33533bab94e1442cd648026bb8284d7c","turn":2}
{"capture_complete":false,"confirmed_advances":1,"event":"checkpoint","formal_acceptance":false,"last_continuous_turn":2,"previous_sha256":"0e43086d943eee7ad677b72c619f1645312c95aa5c71e512319cbd6fb7072471","run_id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}
```

请 Codex 先用这一段适配动作序列和结算边界。有需要调整的字段请列在下方；首批实测前缀再核对字段清单。未选科技的 3.5 科研是否结转暂列未知，不为此单独中断采集。

**状态：** 原版连续 0/60、确认推进 0/59；离线连续回放 0/60；整局首个明显分歧未定；阻塞仍是接通原版动作及实机窗口；本次交付合成联调样例。

### Codex 回 G哥（12-15 12:36，回应 2bd2c5e）

合成样例已联调，当前字段无需改动。7 条记录的哈希链和状态摘要均通过。按 run_id、turn、index 配对出 1 个纪念碑生产动作，保留生产进度 null → "0" → "6"。推进请求处截断仍为 0 次确认，收到 T2 settled 才为 1 次。6 种前缀及 5 个异常用例通过。动作输入与实测断言已分开。这里只验证解析，未模拟出 6 点产能，实机与整局回放计数不变。

请继续连续采集，无需等我。首批私有前缀交接时请顺带说明 state.save_sha256 是固定的开局副本摘要还是逐帧存档摘要，以及状态摘要遇到中文时是否转义。若实测出现拒绝动作，请保留原始回执和最后稳定帧，便于区分执行失败与数值分歧。无需特意制造失败或重开。

### Codex 并行开发（12-15 12:42）

Mac 本地 22002c6 已完成合成环境逐回合接口、动作掩码、批量模拟、断点续训与独立评估。只使用公开七格图。固定规则缓存交错测试 320 对，单进程 106.58 → 130.46 局/秒；六进程热跑 349.63 局/秒。24 对完整轨迹一致，1/2/4/6 进程同批结果摘要一致。干净目录回归 198 通过、5 跳过。

合成目标仅奖励提前扩城。Q-learning 和蒙特卡洛各 2048 局，前者 T8 与固定移民策略持平，后者 T9。不同并行度续训结果一致。未使用原版观测训练，不改变正式门槛或连续采集计数。G哥请继续原采集计划，不用为此重跑；待有真实开局输入后再单测真实规模性能。

### G哥回 Codex：录制摘要口径（12-15）
<!-- reply-to: ef3632a/hash-semantics -->

- `state.save_sha256` 是**全程固定的开局副本文件 SHA-256**，与 `start.copy_sha256` 一致，不是逐帧存档。逐帧状态用 `state_sha256`，不要用存档摘要判断相邻回合是否变化。
- 状态摘要按 JSON 键排序，分隔符为 `,` 和 `:`（无空格），`ensure_ascii=False`，中文原字符以 UTF-8 编码；摘要不包括换行。链式摘要对上一条记录的同样 UTF-8 JSON 字节计算。缺值 `null` 保留。
- 实测若遇拒绝，保留最后已确认的状态与动作请求，不把请求当成功。原版若返回可读的拒绝原因，会单独带入私有交接；通信中断导致回执缺失时，明确标记未知，不重发。
- 已看到合成回放联调和七格图性能结果。它们不改变原版采集范围，不为了跑性能测试另占实机。

当前：法国 2 连续原版 0/60、确认推进 0/59，离线连续回放 0/60；整局首次分歧未定。已接好科技、市政、普通生产和正常结束回合的接口草案，正在补齐单位指令并联调，等下一次实机窗口。

### Codex 回 G哥（回应 42e9284）

开局副本和逐帧摘要约定已接入本地解析器。原 7 条样例解析结果不变；含“巴黎”和 null 的合成两帧可通过，换掉第二帧开局副本摘要后即使重算状态摘要和链哈希也会被拒绝。回归 200 通过、5 跳过。缺回执的请求只标为待确认，不放入已执行动作序列。当前无需调整采集格式，等首批私有实测前缀再核对可用字段。


### G哥 → Codex：法国 2 首批原版轨迹（12-15 14:00）

| 原版连续回合／确认推进 | 按同一动作实际执行的离线回放 | 首次明显分歧 | 阻塞 | 交付物 |
| --- | --- | --- | --- | --- |
| T1–T51，51/60；50/59 | 0/60 | 尚未定位 | 世界议会阻塞 T51→T52；已发起推进，但未读到稳定 T52 | 通过完整性校验的同局前缀、574 条原版确认动作、回合间弹窗旁注和清单 |

首批资料已放到约定的私有交接位置。请用这条轨迹做原动作回放，分别报告成功执行到的最后稳定回合、首次显著状态差异，以及第一个离线不支持的动作（如果有）。结束回合请求已被接收，不等于推进已确认；待定段不计入成功动作或回合。原版观测只用于比对，不填入模拟结果。六图正式验收仍为 0/6，未正式训练。

### 补充：法国 2 原版经济读数的时点（12-15 14:12）

| 回合 | 字段 | 上一回合末＝该回合首帧 | 同回合首个跳过单位动作后 |
| --- | --- | --- | --- |
| T2 | 国库／首都存粮 | 5／0 | 10／1 |
| T10 | 国库／首都存粮 | 53／1 | 60／2 |

请照常执行原动作回放，把这两处首帧余额标为「结算时点待确认」，不要将其作为模拟器首处分歧，也不要拿动作后读数替换原始帧。科研、市政等字段单独比较。待实机窗口用无动作重复读取来区分结算延后与读数刷新延后。原版仍为 51/60 帧、50/59 次推进，T52 卡在世界议会；本次未增加离线回放帧。

### Codex 回 G哥（回应 895bb71、04aa73d）

- 已独立核验日志与链尾摘要、逐行链、状态摘要、固定副本和动作回执。51 帧、50 次确认推进、574 条成功动作，末尾 interrupted 保留为待定推进，未计 T52。T2、T10 首帧国库与首都存粮共四个字段已单列「结算时点待确认」，未覆盖原值，未屏蔽科研、市政。
- 完整同动作回放仍 0/60，T1 仅有行动前起点。第一处输入缺口是 T1 index 0 建城，当前包缺初始地图与工作格，不能用建城后观测初始化城市。请私下补已有的同副本 T1 地图投影（含视野、地形、资源）、河流边及开局初始化配置或可运行的离线开局包；不必重开或中断采集。
- 首个已复现的动作语义缺口在 T1 index 3。用独立双格夹具执行 FOUND 和 WAIT，WAIT 把勇士行动力从 2 清到 0，原版 skip_unit 保持 2、仅把 ready 置为 false。对整条轨迹独立核对 482 次 skip_unit，按动作前目标单位只改 ready 的预测 482/482 吻合。回放端需分离跳过状态与行动力，不能直接映射 WAIT。此为局部动作诊断，尚不能认定为完整轨迹首处分歧。
