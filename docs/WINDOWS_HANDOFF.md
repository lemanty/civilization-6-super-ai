# Windows 接手手册 · 首都生产模型 · 联机速度

## 可以直接交给另一台设备上 GPT 的任务

> 在这台 Windows Steam 电脑上打开本仓库，先读本文件和 README。按下面顺序验证 Python 环境、演示训练、独立进程加载模型、FireTuner 只读连接和空队列的单次提交。逐步记录命令、退出状态、游戏版本、首都、候选与实际队首。然后按 v2 数据约定实现或对接真实数据导出，用独立实验目录训练。报告哪些结果来自演示，哪些来自原版。遇到游戏未安装、未载入存档或需要我在游戏中点选时，说明具体需要的操作。此次目标是离线训练与真实数据接入；自动结束回合、长局接管和 PPO 属于后续工作。

## 取代码与安装

仓库可用 Git 克隆，也可以把交付 ZIP 解压到普通文件夹。用 PowerShell 进入有 README.md 的那一层。建议 Windows x64 + Python 3.11 x64。首次安装依赖需要联网，随后训练和预测均在本机 CPU 上运行。无需激活虚拟环境。

```powershell
git clone https://github.com/lemanty/civilization-6-super-ai.git
cd civilization-6-super-ai
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tools/production_model.py train examples/demo.jsonl runs/demo-01
.\.venv\Scripts\python.exe tools/production_model.py predict runs/demo-01/model.json examples/decision.json
```

ZIP 用户从创建虚拟环境那行开始。再次训练请用新目录名。若提示找不到 py，安装带 Python Launcher 的 64 位 Python 3.11；若导入 XGBoost 时报告 DLL 缺失，检查架构及 Microsoft Visual C++ Redistributable。[XGBoost 安装说明](https://xgboost.readthedocs.io/en/stable/install.html)

演示文件含 30 张虚构地图、90 个决策、180 个候选结果，标签按预先写定的威胁阈值生成。默认种子 42 时报告应列出 24 张训练图和 6 张验证图。预测示例中可见敌军有两支，预期推荐 UNIT_SLINGER。检查 source 为 demo。输出目录含可移植的 model.json（内嵌动作词表、实验标识和来源）和 report.json（数据哈希、分组和指标）。跨设备拷贝模型时请使用相同版本工具和依赖。[XGBoost 模型文件说明](https://xgboost.readthedocs.io/en/stable/tutorials/saving_model.html)

## 游戏端验收

打开《文明 VI》的 Tuner（游戏提示会禁用成就），重启，载入联机速度（Online）的单人测试存档，建立首都，停在己方回合。先运行只读命令，再在空队列测试存档执行一次提交：

```powershell
.\.venv\Scripts\python.exe tools/check_capital.py
.\.venv\Scripts\python.exe tools/check_capital.py --enqueue
```

成功的证据包括首都名、提交前队列长度、提交单位、从 GameCore 读回的同一个单位。连接失败时检查本机 4318 端口及游戏状态。遇到“已提交但未确认”先查看真实队列。此探针按自己的固定优先级选单位；预测命令独立运行，仅返回建议。首都探针目前不导出完整训练记录。

新征服主实验使用 `online-domination-v1`，可接入军事单位、工人和无选址要求的科研文化建筑，见[征服采集约定](DOMINATION.md)。已有实验保留各自标识和数据。骑手实验使用固定标识 online-horse-rush-v1，并增加策略字段，详见 [联机速度小马一波](HORSE_RUSH.md)。

## 接真实数据的约定

训练输入为 UTF-8 JSONL，每行一个决策。参考 examples/demo.jsonl 的第一行。预测输入为单个 JSON 对象，参考 examples/decision.json。下列字段定义也供 Windows GPT 实现采集器使用：

| 字段 | 来源与语义 |
| --- | --- |
| version / source | 整数 2；训练记录标记 game 或 demo。一个文件仅用一种来源。 |
| game_speed | 从存档对应游戏会话读取 GAMESPEED_ONLINE。探针打印速度并在速度不符时停止。旧记录须先核实对应存档速度才能转换；旧模型可在旧提交复现，新实验重新训练。 |
| experiment | 同一目标、游戏规则、后续控制器及成功判据使用同一版本标识，例如 opening-two-cities-t50-v1。实机配置另存随数据的说明，改变目标或控制器后更换标识。预测时沿用建模标识。 |
| map_id / decision_id | 同地图的所有重打、分叉和派生存档共享稳定 map_id；每个原始决策在该图中有唯一 decision_id。用游戏种子、地图种子、配置标识构造地图 ID。仅用于划分与审计。 |
| state.turn / population | 选择生产前的游戏回合和首都人口。 |
| state.production_per_turn | 选择前 UI 所示首都每回合生产力；保存数值及小数。 |
| state.visible_enemy_units | 决策时首都中心六格内己方当前可见、与己方交战的敌方作战单位数（包含敌对蛮族）。未知地块不计。缺测应重采或剔除记录，不能补成零。 |
| candidates[].action / turns | 决策时原版可合法开始生产的候选及当时预计生产回合数。首版候选域建议固定为无选址要求的单位；ID 例如 UNIT_SLINGER。只读观察和实机提交共用候选域。推理忽略训练集未见过的单位并报告；全部未知时交回固定策略。 |
| candidates[].result | 实际执行、核对队首后，按固定后续策略跑到规定终点，成功记整数 1、失败记 0。未尝试、未确认或中断的分支填 null。一个决策可仅有一个已知结果；同一父存档不同候选的结果合并为同一行。整行均未知时留在原始日志，跳过训练导出。 |

**采集顺序。** 先拍选择前的状态与合法候选，连同配置、原始存档、决策编号保存；再实际提交并记录读回。优先在部分训练开局上尝试两个不同候选，后续动作使用同一控制器。达到终点后回填 result，生成上述 JSONL。第一个目标可用“第 50 回合仍控制自己的首都且拥有至少两座自建城市”。征服胜利另开 experiment。只有高手生产顺序的文本可以生成对照套路，不能据此给未选动作贴失败标签。只记录一种固定策略的结果会留下动作选择偏差；模型在未见局面的建议最终仍需原版成对评测。

建议把实机数据放在 data/game.jsonl，把当前局面放在 data/current.json。先单独保留最终验收地图；下方训练命令内部只按地图切分训练和开发验证集。至少三张地图，训练分区要有成功和失败两类样本；这个条件仅保证流程可运行。

```powershell
.\.venv\Scripts\python.exe tools/production_model.py train data/game.jsonl runs/game-01
.\.venv\Scripts\python.exe tools/production_model.py predict runs/game-01/model.json data/current.json
```

**怎么读指标。** validation_brier 是已观察候选的预测得分与真实 0/1 结果之间的平均平方误差，越低越好；对照 constant_baseline_brier 使用训练集平均成功率。decision_top1_successes / comparisons 仅统计所有候选都有结果、训练中见过这些动作且该局面存在胜负差异的验证决策。分母为 0 时无法评估选择质量。训练集未覆盖的候选标签数量另列。输出 score 是当前实验的模型估计，解释时需考虑数据覆盖和校准；在相同未知地图上以冻结的模型和固定策略分别实际游玩，才可比较游戏胜率。

## 接手状态和资料

已实现离线训练、分图验证、保存与加载、候选打分；M0 单次交互脚本已实现。真实 Windows 连通性、自动候选导出、后续控制器、终局结果采集和原版胜率仍需设备侧验证或开发。data/、runs/ 和虚拟环境默认不进入 Git。建议保留游戏版本、种子、分叉来源、采集日志、训练报告和对应模型以便复现。

- [仓库 README 与训练设计](../README.md)
- [FireTuner 连接与生产操作参考](https://github.com/lmwilki/civ6-mcp)
- [原版长局工具评测与数据](https://huggingface.co/datasets/civbench/civbench-v1)
- [人类开局记录示例](https://forums.civfanatics.com/threads/6otm04-opening-actions.607323/)
