# 逃离校园实验室

校园主题密室逃脱桌面网页项目，使用 React / TypeScript / Phaser、FastAPI 与 SQLite。复用规则后端、账号、AI伙伴和存档体系，通过程序约束合法关卡结构，由AI生成故事、名称与谜面参数。

**评阅入口** · [本地启动](#本地运行) · [快速复现](REPRODUCE.md) · [教师索引](docs/TEACHER-REVIEW.md) · [当前结果和失败记录](evidence/project/stages/v5-comprehensive-review-20261216/README.md)

12 月 16 日复审保留现有四种顺序结构和旧存档。运行美术已转 WebP。首次评阅可先按[复现说明](REPRODUCE.md)跑一轮离线检查，或直接双击[匿名试玩表](docs/review/playtest.html)。完整评分原件仍在仓库中。[17 项复审处置](docs/v5-comprehensive-review.md)

## 当前功能与状态

- 经典三房间；生成关卡支持五类校园主题、1–3房间及难度选择。程序负责合法骨架、答案、证明/回放和操作说明，AI负责有限结构内的内容变化。
- 五主题手绘场景与物件共74张独立原图，背景及外观有有限候选，按关卡稳定选择；刷新和读档保持一致，素材允许重复。
- 本机账号注册/登录、私人进度、多时刻存档/读取/删除、免费三级提示与可选真实AI伙伴。
- 作者主动发布到共享大厅，其他本机账号独立挑战；每关卡记录每账号最快连续用时，标注作者及辅助使用。同轮读档继续计时，跨轮读档转练习；取消共享后已有参与者仍可继续。
- 新关卡展示规则难度。已有足够合格数据时可显示校准结果，进行中的共享挑战沿用开赛时的难度快照。课程难度检查覆盖自动结构与合成算例，尚待真人盲测。[难度协议](docs/v5-difficulty-calibration-protocol.md)

12 月 9–10 日的 `0b49930` 至 `f8bfa11` 更新包含难度校准与快照、便携启动、契约同步和跨平台测试修复。共享、连续计时、排行榜、跨轮练习和取消共享后的入口已于 11 月 5 日由本人核验。[原话及时间顺序原图](evidence/project/human-reviews/v5-sharing-leaderboard/round-01/review.md)

仅支持桌面鼠标/键盘，目标尺寸1280×720、1920×1080。当前是本机开发版本，无发布tag、公网部署或Actions；技术结果和局部本人反馈不等于整版发布验收。[当前状态](STATUS.md) · [计划与剩余边界](PLAN.md) · [功能/26项要求证据](docs/V5-DELIVERY.md)。

## 本地运行

在现有项目环境中双击 [启动新版.cmd](启动新版.cmd)，健康检查通过后打开 [游戏入口](http://127.0.0.1:8001/)。网页需服务运行，不能双击游戏HTML替代后端。启动器复用依赖和 `frontend/dist-v5/`，不自动安装或构建。

如需指定 Python，可将 `CAMPUS_PYTHON` 指向已安装项目依赖的 `python.exe`。未指定时，启动器依次检查当前虚拟环境、当前 Conda 环境、仓库内的虚拟环境和系统命令，并提示缺失依赖。

首次克隆若尚无依赖及构建，在仓库根目录执行以下准备；已有环境无需重复：

```powershell
python -m pip install -r backend/requirements.lock.txt
npm.cmd --prefix frontend ci
$env:VITE_GAMEPLAY_VERSION = 'v5'
$env:CAMPUS_BACKEND_URL = 'http://127.0.0.1:8001'
npm.cmd --prefix frontend run build
python -B -X utf8 -m scripts.run_v5 --open-browser
```

V5 也可通过 `python -m scripts.run_v5 --open-browser` 启动。V5 开发模式使用 `python -m scripts.run_v5 --dev --open-browser`，前端地址为 `http://127.0.0.1:5174/`。经典模式使用 `python -m scripts.dev --provider mock --open-browser`。更多运行与数据政策见 [V5说明](release/V5.md)。无需服务的素材预览可双击 [美术图集.html](美术图集.html)。

账号、关卡和存档在本机服务保存。V5为 `data/game-v5.sqlite`，经典库独立保留；共享升级前保存一致性备份，不将数据库提交Git。经典玩法、已生成关卡、免费提示无需Key；新生成与真实伙伴需玩家临时输入Key并使用自己的额度，不自动付费重试。不要将服务直接暴露到公网。

## 文档与材料

| 入口 | 用途 |
|---|---|
| [架构与模块边界导航](docs/ARCHITECTURE-CURRENT.md) | 区分现行 V5 生产主线、经典兼容层与历史归档目录 |
| [试玩数据导入](scripts/import_human_playtest.py) · [结对记录空表](docs/review/peer-record.md) | 按关卡排除重复、作者、外部攻略记录，保留辅助尝试在分母中。默认分析不写库 |
| [老师评阅索引](docs/TEACHER-REVIEW.md) | 按课程要求阅读设计、实现及实际证据 |
| [正式构建计划](docs/v5-build-plan.md) / [共享扩展规格](docs/v5-sharing-leaderboard-plan.md) | 范围、规则、任务依赖、验收与边界 |
| [PLAN](PLAN.md) / [STATUS](STATUS.md) / [DECISIONS](DECISIONS.md) / [AGENTS](AGENTS.md) | 当前进度、历史决策与开发约定 |
| [固定证据入口](evidence/project/README.md) / [阶段索引](evidence/project/index.json) | 自动结果、日志、实验、评价及真人核验 |
| [接口合同](contracts/v2/README.md) / [观测与评价标准](docs/v5-evaluation.md) | 类型/路由和生成阶段观测方式 |
| [工程实验](experiments/v5/README.md) / [本版检查器](evaluation/current.py) / [旧版评价](evaluation/v5/README.md) | 区分当前实测、确定性检查和历史模型判读 |
| [原始根文档归档](docs/history/repository-notes-20261111/README.md) | 精简前的完整正文、来源及原字节 |

旧测试与付费评价仅说明对应源码及样本。11月2日C1–C3真实评价3/3 PASS不覆盖后加的共享代码；六次生成样本全部通过也不是普遍成功率统计。五主题整体体验、普遍AI质量及真人时长/难度仍有未确认范围。后续按实际改动做必要定向验证，不因文档整理重复全套测试或付费调用。
