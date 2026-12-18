# 逃离校园实验室

一款在本机浏览器运行的校园密室逃脱游戏。玩家通过观察场景、收集线索和解开机关离开房间。项目使用 React、TypeScript、Phaser、FastAPI 和 SQLite。

[教师评阅](docs/TEACHER-REVIEW.md) · [免密钥试玩](#免密钥试玩) · [轻量获取](#轻量获取) · [本地运行](#本地运行) · [离线复现](REPRODUCE.md) · [当前状态](STATUS.md) · [文档导航](docs/DOCUMENT-MAP.md)

## 免密钥试玩

**从 GitHub 直接评阅**　看[试玩入口截图](evidence/project/stages/v5-demo-experience-20261218/screenshots/demo-start-1280.png)、[程序实测与日志](evidence/project/stages/v5-demo-experience-20261218/README.md)和[本人早期试玩与反馈](evidence/project/human-reviews/v5-comprehensive-review-20261216/round-01/review.md)。仓库保留评分原件，游戏需要在本机启动。

1. 按[本地运行](#本地运行)启动，注册一个本机账号。在“我的关卡”点击 **试玩示例关卡**。进入《雨夜天文社 · 最后一张底片》，先找前厅的黄铜门钥匙，再查看门锁控制器。
2. 在“进度与存档”保存一个时刻。返回“我的关卡”，再次打开示例即可继续。每个账号只保存一份示例，私人进度不上榜。
3. 想试排行榜时，在下方关卡列表点击 **发布关卡**。退出后换一个本机账号，从“共享大厅”开始计时挑战。通关后可查看本关名次和个人最佳。

示例是预设的三房间普通关卡，沿用生成关卡的校验、谜题、存档和共享规则。上述步骤无需模型服务。只有另行选择 AI 生成或在线伙伴才需要自己的 API Key。

## 当前功能与状态

- **探索与解谜**　可直接游玩经典三房间，也可以从雨夜天文社、图书馆档案、化学实验室、计算机机房和校园广播室中选择主题，设置 1–3 间房和难度。
- **生成约束**　程序负责结构、通行条件、操作说明、答案和回放。AI 生成主题内的叙述、名称和谜面参数。使用四种顺序变体和有限的场景、物件组合，刷新与读档保留关卡内容。
- **个人进度**　本机账号分别保存关卡与进度。可创建、读取、删除多份存档，使用三级免费提示和可选 AI 伙伴。
- **共享挑战**　作者主动发布固定关卡，其他本机账号独立挑战。每关按账号保留最快成绩，标记作者与辅助使用。离线和同轮读档不暂停计时，跨轮读档转练习。取消共享后原参与者仍可继续。
- **难度**　优先显示规则预测。有足够合格样本时可显示校准结果，挑战保留开局难度快照。[难度口径](docs/v5-difficulty-calibration-protocol.md)

项目面向本机桌面，检查尺寸为 1280×720 和 1920×1080。无须启动服务即可看[美术图集](美术图集.html)。要核对完成情况和未验证范围，请看[状态摘要](STATUS.md)。

## 轻量获取

只想体验游戏或复核最近一次离线结果时，在一个新目录的上级打开 PowerShell，使用以下命令。已有完整仓库的开发者无需切换自己的工作区。

```powershell
git clone --filter=blob:none --depth 1 --branch main --no-checkout https://github.com/liy222/campus-lab-escape.git campus-lab-light
if ($LASTEXITCODE -ne 0) { throw "请检查 GitHub 连接和仓库访问权限" }
Set-Location -LiteralPath campus-lab-light
git sparse-checkout set --cone backend contracts docs/review evaluation/schemas evaluation/v5 evaluation/trusted experiments/v5 frontend scripts tests/api tests/v5 evidence/project/stages/v5-demo-experience-20261218
if ($LASTEXITCODE -ne 0) { throw "请检查 Git 是否支持稀疏检出" }
git checkout main
```

这份检出含 V5 源码、运行素材、测试和本轮离线证据。按下方说明运行，或从[教师评阅索引](docs/TEACHER-REVIEW.md)核对已有结果。按需补充以下材料时通常需要联网。

- 查看[本人试玩记录、原话和截图](evidence/project/human-reviews/v5-comprehensive-review-20261216/round-01/review.md)，在新目录运行 `git sparse-checkout add evidence/project/human-reviews`。
- 需要当前版本的全部文件时运行 `git sparse-checkout disable`。需要更早提交时再运行 `git fetch --unshallow origin`。

## 本地运行

已安装依赖并构建 V5 时，双击根目录的 [启动新版.cmd](启动新版.cmd)。健康检查通过后会打开[游戏入口](http://127.0.0.1:8001/)。游戏需要本地服务，单独打开 HTML 只能浏览静态材料。

如果在终端能运行、双击却找不到依赖，可按[启动器说明](release/V5.md#启动与停止)为本机指定 Python。启动器也会识别项目中的 `.venv` 和 `.venv-review`。

首次准备请使用新项目环境，在仓库根目录打开 PowerShell。已具备这些依赖和构建时可跳过相应步骤。

```powershell
python -m pip install -r backend/requirements.lock.txt
npm.cmd --prefix frontend ci
$env:VITE_GAMEPLAY_VERSION = 'v5'
$env:CAMPUS_BACKEND_URL = 'http://127.0.0.1:8001'
npm.cmd --prefix frontend run build
python -B -X utf8 -m scripts.run_v5 --open-browser
```

手动输入用户名和密码。示例、经典关卡、已保存的关卡、共享挑战和免费提示均可直接使用。AI 生成和在线伙伴会消耗使用者的模型额度。生成失败不会自动付费重试。

停止服务时在自己打开的启动窗口按 Ctrl+C。选择 Python 环境、开发模式、经典版入口、数据库和恢复方式见 [V5 运行说明](release/V5.md)。请勿把本机服务直接开放到公网。

## 文档与材料

| 要做的事 | 入口 |
|---|---|
| 核对课程要求和复审结论 | [评阅索引](docs/TEACHER-REVIEW.md) · [17 项处置](docs/v5-comprehensive-review.md) · [结果与失败记录](evidence/project/stages/v5-comprehensive-review-20261216/README.md) |
| 查范围、规则与实现 | [计划](PLAN.md) · [技术决定](DECISIONS.md) · [架构](docs/ARCHITECTURE-CURRENT.md) · [接口合同](contracts/v2/README.md) |
| 做一次复现或记录体验 | [复现说明](REPRODUCE.md) · [匿名试玩表](docs/review/playtest.html) · [结对记录模板](docs/review/peer-record.md) |
| 查评分原件或继续开发 | [固定证据入口](evidence/project/README.md) · [历史原文说明](docs/DOCUMENT-MAP.md#历史原文) · [协作规范](AGENTS.md) |
