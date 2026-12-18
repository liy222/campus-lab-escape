# 课程评阅与评分材料索引

## 本次提交的查证入口

项目由本人开发，AI 协助实现与验证。目标为本机运行的 V5 桌面游戏。[当前状态](../STATUS.md)区分技术结果和实际反馈，[文档导航](DOCUMENT-MAP.md)说明如何核对旧版原文。

| 评阅目的 | 推荐入口 | 可直接核对的材料 |
|---|---|---|
| 从 GitHub 看产品 | [免密钥试玩](../README.md#免密钥试玩) · [实际画面与测试日志](../evidence/project/stages/v5-demo-experience-20261218/README.md) | 打开预设关卡、取钥匙、核对资料、通关和共享。预设内容与真实模型生成分开验证 |
| 本机运行或重做一次 | [轻量 Git 检出](../README.md#轻量获取) · [离线复现](../REPRODUCE.md) | 检出后可核验下方 8 项结果，或从源码重新运行，写入新目录 |
| 核对本人实际试玩 | [真人记录与时间线](../evidence/project/human-reviews/v5-comprehensive-review-20261216/round-01/review.md) | 14 张历史原图、10 张本次自动截取的游戏画面和[同关两次通关数据](../evidence/project/human-reviews/v5-comprehensive-review-20261216/round-01/playtest.json)。轻量检出可运行 `git sparse-checkout add evidence/project/human-reviews` |
| 查历史原件及变更过程 | [完整仓库](https://github.com/liy222/campus-lab-escape) | 在相同提交查看原始材料，或按轻量获取说明补齐本地文件和历史 |

### 核对当前提交

12 月 18 日的[运行登记](../evidence/project/stages/v5-demo-experience-20261218/automated/launcher/run.json)绑定了 469 个输入。[18 项定向测试](../evidence/project/stages/v5-demo-experience-20261218/automated/launcher/pytest.txt)覆盖准入、账号隔离、存档、难度、计时、恢复及评价器校准，[8 项限定判断](../evidence/project/stages/v5-demo-experience-20261218/automated/launcher/assessment.json)均通过。以下命令只读核对已有结果。实际重跑见[复现说明](../REPRODUCE.md)。桌面交互另有 [Edge 观察记录](../evidence/project/stages/v5-demo-experience-20261218/automated/edge.jsonl)。

```powershell
python -B -m evaluation.current evidence/project/stages/v5-demo-experience-20261218/automated/launcher --expected-sha256 f2619bb25eb8ece5b3e6d4e9e15afd41d12b5e4f9468f3a558afee49452a18ac
```

核对时使用同一提交的源码和材料。新增、遗漏或改动受检文件都会影响结果。登记摘要说明输入与结果的对应关系，无法证明执行人身份。

### 对抗组需求 FP-DIFF-01

智序 FilePulse 要求区分房间规模与实际难度。12 月 18 日在 [dda0ead](https://github.com/liy222/campus-lab-escape/commit/dda0eadb1fdcc55117c9c25b6f2d53128e98425d) 核对了对方提供的 [13 份输入](../tests/v5/fixtures/peer_challenge_20261204/MANIFEST.json)和[场景清单](../tests/v5/fixtures/peer_challenge_20261204/cases.json)，与仓库副本逐字节一致。[本组复跑日志](../evidence/project/stages/v5-demo-experience-20261218/automated/peer-difficulty.txt)记录了命令、30 项通过、1 条警告和退出码 0。尚无对抗组复验结论。

| 核查项 | 本次验证范围 |
|---|---|
| CH01-AC01、02 / BB-01 | 覆盖 1 至 3 房、三档难度的 9 种组合。按相同房数比较首通时间和提示率，谜题数相同也可以属于不同难度。顺序检查使用合成数据。 |
| CH01-AC03、04 / BB-02、03 | 给定的叙事矛盾、提示后仍无法推进等样例判为缺陷。单列作者、复玩、使用辅助或已声明查看攻略的记录。结算评级不参与难度校准。 |
| CH01-AC05、06 / BB-04 | 校准独立保存，重载、读档后保留原定义、答案和历史成绩。样本不足或偏差超过一档时标记待实测，单关计时榜仍可用。 |
| DQ-01 部分完成 | [协议](v5-difficulty-calibration-protocol.md)规定独立样本中预测误差不超过一档的比例至少为 85%。[已有记录](../evidence/project/stages/v5-demo-experience-20261218/automated/launcher/difficulty.json)中 18 个固定合成用例有 17 个满足这一误差范围。尚缺未参与调参的独立样本，真人首玩效果未验证。 |
| DQ-02 时序检查通过 | [模拟时钟记录](../evidence/project/stages/v5-demo-experience-20261218/automated/launcher/difficulty-change.json)显示，重校准前开赛的 A 结算时仍用 1.0.0，之后加入的 B 用 1.1.0。榜单各自匹配开赛版本。 |

另已检查 Windows 启动器的解释器选择和创建页的房数、难度说明。[本人通关反馈](../evidence/project/human-reviews/v5-demo-experience-20261218/round-01/review.md)单独保留。后续可用[匿名试玩表](review/playtest.html)采集独立首玩记录。

### 查前期评审依据

1. [问题、边界与 17 项处置](v5-comprehensive-review.md)说明要验证哪些承诺，其中哪些保留为限制。
2. [当前架构与数据边界](ARCHITECTURE-CURRENT.md)可追到 Web 入口、规则、临时密钥、计时和存档。
3. [一次离线复现](../REPRODUCE.md)提供正例、反例和空白结对记录。无需真实账号或模型调用。
4. [实测与第一次失败](../evidence/project/stages/v5-comprehensive-review-20261216/README.md)包含同条件对照、命令、退出码、截图和回归。先看完整结果，再读单个通过项。
5. [课程要求与评阅结论](review/course-check.md)逐条注明可判定范围、尚需谁提供证据，以及怎样核对评价器本身。

12 月 16 日的[完整运行记录](../evidence/project/stages/v5-comprehensive-review-20261216/portable.md)对应 466 个输入、810 项测试和 496 个子测试。原日志第 265 行对应 DQ-02，第 717 行对应迁移与恢复副本。核对旧摘要请使用[当时的源码与说明](https://github.com/liy222/campus-lab-escape/blob/4f7436f454910f7ea08c6b98d7f8ae1dcde4b511/docs/TEACHER-REVIEW.md)。本次仅做定向回归。

本人另在 Edge 实际通关，正式用时 **3:52.903**，主观难度 **2/5**。11 月 5 日同关作者成绩为 **9:53.383**。两条记录都用于检查可玩性与计时，按[难度协议](v5-difficulty-calibration-protocol.md)分别归为复玩和作者。该关尚无可用于独立首玩校准的本人样本。外组结论和正式发布仍待确认。

## 快速复现

首次复现请看[准备与运行方法](../REPRODUCE.md)。下面的单项检查不需要密钥、玩家数据库或真人参与。

### 单项复现

在仓库根目录使用已安装 [Python 锁定依赖](../backend/requirements.lock.txt)的解释器。下列命令检查共享挑战的难度快照隔离，使用仓库合成夹具和 pytest 临时数据库。

```powershell
python -m pytest -q tests/v5/test_difficulty_calibration.py::test_dq02_live_recalibration_during_active_shared_challenge
```

预期 1 项通过。先开赛的玩家保留旧快照，后开赛的玩家拿到新版本，关卡定义和旧尝试记录可以对照。 [快照规约](v5-difficulty-calibration-protocol.md#33-并发时序保证玩家-a-挑战中--后台升版-110--玩家-b-加入--玩家-a-结算) · [测试入口](../tests/v5/test_difficulty_calibration.py) · [12 月 10 日历史日志](../evidence/project/stages/course-review-current-20261210/automated/pytest-fixture-recheck.txt) · [12 月 16 日具名节点](../evidence/project/stages/v5-comprehensive-review-20261216/automated/portable/pytest.txt#L265)

## 建议阅读顺序

先看[项目首页](../README.md)和[复审任务卡](v5-comprehensive-review.md)，再按下表阅读。对应课程的“意图 → 问题定义 → Specification → Plan/Tasks → Harness → 实现与证据”，每一环均提供可查看的版本化材料。

| 课程要求/表单项 | 仓库材料 | 可以核查什么 |
|---|---|---|
| 需求、问题定义 | [V5 初始计划及修订](v5-build-plan.md)、[共享扩展计划](v5-sharing-leaderboard-plan.md) | 需求来源、为什么做、用户流程、范围与不做项；计划不等于执行证明 |
| 可验证规约 | [早期 SPEC](SPEC.md)、[V5 共享规则](v5-sharing-leaderboard-plan.md)、[难度协议](v5-difficulty-calibration-protocol.md)、[正式计划验收矩阵](v5-build-plan.md)、[API合同](../contracts/v2/README.md)、[路由](../contracts/v2/routes.json)、[Schema](../contracts/v2/api.schema.json) | 稳定需求、规则、状态与失败条件，接口类型和隐私边界 |
| ADR、前置研究与取舍 | [DECISIONS](../DECISIONS.md)、[正式计划ADR与修订](v5-build-plan.md)、[结构设计专项](../review/findings/v5-structure-diversity.md) | 为什么采用程序合法骨架、AI内容变化、规则操作说明；代价与有限多样性 |
| 项目级Harness | [AGENTS](../AGENTS.md)、[当前复现与证据](../REPRODUCE.md)、[历史观测约定](v5-evaluation.md)、[检查入口](../scripts/check_v5.py)、[证据工具](../scripts/evidence_hub.py) | 文件归属、工具与权限、定向验证、日志/证据来源及付费约束；双层Harness设计见正式计划 |
| Global / Plan / Tasks | [PLAN](../PLAN.md)、[STATUS](../STATUS.md)、[正式计划任务卡](v5-build-plan.md)、[共享分阶段依赖](v5-sharing-leaderboard-plan.md) | 总目标、依赖、文件归属、验收条件、实际完成及剩余范围 |
| 可执行代码与评测证据 | [后端](../backend/app/)、[前端](../frontend/src/v5/)、[测试](../tests/v5/)、[固定证据入口](../evidence/project/README.md)、[阶段索引](../evidence/project/index.json) | 代码、实际测试入口、运行结果/退出码、截图、失败与修复、真人反馈 |
| 其他：数据/训练说明 | [V5工程实验](../experiments/v5/README.md)、[当前离线检查](../evaluation/current.py)、[历史评价](../evaluation/v5/README.md)、[早期实验目录](../experiments/) | 使用有限合成数据与历史模型样本。项目未开展模型训练或微调 |

## 规则、责任和恢复

| 当前判断 | 界限与归属 | 核查入口 |
|---|---|---|
| 功能范围 | 同一本机服务的桌面玩法。共享是固定关卡和独立会话，作者可参榜。新谜题、多用户同时推进一局、公网和手机均未纳入。 | [已接受范围](../PLAN.md#已接受的范围)、[共享规则](v5-sharing-leaderboard-plan.md#目标与边界) |
| 谁批准变更与冲突怎么处理 | 用户确认范围和付费授权，Main 维护规格与决策。接口与规则由规格合同裁定，证据冲突查版本、执行范围和实际观察。适用范围冲突时暂停受影响任务。 | [正式计划的裁决来源](v5-build-plan.md#8-source-of-truth--host--visibility)、[决策顺序](../DECISIONS.md)、[当前编号](v5-review-identifiers.md) |
| 本机数据风险 | Main 处理迁移与保留证据，涉及玩家恢复时由数据所有者确认。回退前保留升级库和日志，验读隔离备份。 | [共享升级恢复](v5-sharing-recovery.md) · [具名合成库演练](../evidence/project/stages/course-review-recovery-20261126/README.md) |
| 结算与成本风险 | 轮次成绩和回执同事务，查榜从完赛记录得出。真实模型调用由用户先授权额度，预算与用量不明时按原门控处理。 | [排行榜 ADR](v5-sharing-ranking-adr.md)、[当前评价范围](review/course-check.md) |

## 历史阶段的实际证据

2026-11-25 [对抗组反馈改进与验证记录](../evidence/project/stages/course-review-improvements-20261125/README.md)汇集旧评价字节校验、排行榜对照和两项定向测试。同行复现入口见[同轮读档保留挑战计时](peer-sharing-check.md)。

[11 月交付与 26 项要求映射](V5-DELIVERY.md)保留旧版本的界面和合同说明。下表的历史登录截图包含当时的用户名选择器，当前界面改用手动输入。原图用于核对当时报告的行为。

| 主题 | 自动执行/评价 | 本人核验及范围 |
|---|---|---|
| 共享与排行榜 | [交付](../evidence/project/stages/v5-sharing-leaderboard/reviews/delivery.md)、[独立QA](../evidence/project/stages/v5-sharing-leaderboard/reviews/qa.md)、[阶段元数据](../evidence/project/stages/v5-sharing-leaderboard/stage.json) | [11月5日原话、9张不同原图及10附件来源](../evidence/project/human-reviews/v5-sharing-leaderboard/round-01/review.md)：同轮读档继续计时、跨轮练习、排行及取消后的访问等；未自动扩为整版接受 |
| 账号与私有数据隔离 | [API及桌面检查](../evidence/project/stages/v5-login-usernames/reviews/qa.md) | [错误密码拒绝、跨账号关卡/存档隔离及本人截图](../evidence/project/human-reviews/v5-login-usernames/round-01/review.md) |
| Key临时使用及清空 | [专项实际结果](../evidence/project/stages/v5-key-safety/reviews/qa.md) | [本人反馈及自动辅助图来源](../evidence/project/human-reviews/v5-key-safety/round-01/review.md)，自动图不冒充本人截图 |
| 生成可靠性 | [六次获批真实样本](../evidence/project/stages/v5-generation-reliability/evaluation/real-summary.json)、[交付边界](../evidence/project/stages/v5-generation-reliability/reviews/delivery.md) | [本人定性反馈](../evidence/project/human-reviews/v5-generation-reliability/round-01/review.md)；六次成功不外推总体成功率 |
| 美术/主题与UI | [手绘重建](../evidence/project/stages/v5-handpainted-rebuild/reviews/delivery.md)、[五主题变化扩充](../evidence/project/stages/v5-theme-variation/reviews/delivery.md)、[无需服务的图集](../美术图集.html) | [画风局部反馈](../evidence/project/human-reviews/v5-handpainted-rebuild/round-02/review.md)，五主题整体接受尚未明确 |
| Evaluation与Observability | [标准/观测设计](v5-evaluation.md)、[工程实验原结果](../evidence/project/stages/history-v5-engineering/automated/experiments/result.json)、[有限C1–C3实际真实评价](../evidence/project/stages/v5-conservative-recovery/reviews/execution.md) | [本人接管原话](../evidence/project/human-reviews/v5-current-evaluation/round-01/review.md)；真实评价为11月2日固定源码范围，不覆盖后续共享实现 |

### 12 月 9–10 日外部复审基线

12 月 9–10 日的 `main` 增加难度标签、共享挑战快照隔离和便携启动，并同步契约及跨平台测试。外部复审基线为 `f8bfa11`。当时交付的自动运行见[实际结果](../evidence/project/stages/course-review-current-20261210/README.md)，共享玩法的本人检查见 `eea8e97` 归档。

下表对应上述时点。历史诊断引用的源码行号按当时版本理解，现行处置见[复审矩阵](v5-comprehensive-review.md#外部评审第四版逐项处置)。

| 外部复审发现 | 当时核对结论 | 凭据 |
|---|---|---|
| 生成结构有限，难度缺少真人数据 | 四种单链变体仍是当前结构边界。DQ-01 区分 9 格自动结构、18 条合成算例和待采集的真人样本 | [结构选择](https://github.com/liy222/campus-lab-escape/blob/f8bfa11fbd7fff1b6ea365ed2d5c42d422eb7ef1/backend/app/domain/structure_variants.py#L61) · [难度报告](../evidence/project/stages/course-review-current-20261210/automated/difficulty.json) |
| 旧登记摘要漂移 | 以 `f8bfa11` 的 Git 文件字节复算，71 项中 29 项不同。11 月 2 日 C1–C3 结论绑定原源码与证据 | [历史评价登记](../evaluation/v5/registration.json) · [摘要核对](../evidence/project/stages/course-review-current-20261210/automated/repository-audit.json) |
| 生成任务缺少全局限额 | 现有事务限制全局 2 个、每账号 1 个在途任务。进程重启时在途任务仍会中断，并按阶段留下失败或未知状态 | [并发和重启处理](../backend/app/storage/v5.py) |
| V2 契约检查退出 2 | 复审命令漏传必填的 `--output`。按正常入口执行退出 0，核查 26 条路由和 196 个生成状态 | [检查入口](../contracts/v2/check_contracts.py) · [实际结果](../evidence/project/stages/course-review-current-20261210/automated/contract-v2.json) |
| 测试依赖证据目录，部分断言太宽 | 原空字符串断言改为检查 `PRECONDITION_FAILED`。当时的 pytest 从本地夹具读取输入，定向检查在省去历史证据目录的临时源码副本运行。Windows 导出引起的夹具换行问题已通过原始字节复测 | [测试夹具与来源](../tests/v5/fixtures/review-fixtures.md) · [运行范围](../evidence/project/stages/course-review-current-20261210/README.md) |
| 历史手绘包存在重复图片 | 逐字节相同的副本共 85 份、约 157 MiB。制作包、验收路径及运行资源均可按清单核查 | [文件对应表](../evidence/project/stages/course-review-current-20261210/automated/art-duplicates.csv) · [历史手绘包验收](../output/art-concepts/asset-pack/accepted.json) |

## 如何理解证据

- `evidence/project/stages/` 是分阶段结果入口，`human-reviews/` 单独存本人原话及来源。旧 `evidence/upgrade/`、`evidence/qa/`、`experiments/`、`evaluation/` 和 `review/` 继续保留。旧评价两份清单按固定摘要对应的原字节存入 Git，登记及程序固定的摘要保留。
- 同一阶段可能先失败再窄补成功；原退出码、运行时间与源码范围保留，不能拼成一次新全套通过。自动截图、用户截图、合成夹具及真实模型样本分别标注。
- 11月2日的真实评价通过记录只覆盖当时的三个 Claim。11月25日的两项定向检查范围见[复评改进记录](../evidence/project/stages/course-review-improvements-20261125/README.md)。
- 11 月整理前的[根文档原件](history/repository-notes-20261111/README.md)与 12 月整理前的[原文及摘要](history/document-roles-20261216/README.md)分别保存。项目流程、发布决定或确认记录请按当时范围解释。
- [同伴记录](review/peer-record.md)与[试玩表](review/playtest.html)可用于采集新反馈。空表不代表真人签署。当前未确认范围见[状态页](../STATUS.md#尚未确认的范围)。
