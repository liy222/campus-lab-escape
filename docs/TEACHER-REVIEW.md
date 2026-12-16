# 课程评阅与评分材料索引

## 12 月 16 日交付 · 建议先看这五处

1. [问题、边界与 17 项处置](v5-comprehensive-review.md)说明要验证哪些承诺，其中哪些保留为限制。
2. [当前架构与数据边界](ARCHITECTURE-CURRENT.md)可追到 Web 入口、规则、临时密钥、计时和存档。
3. [一次离线复现](../REPRODUCE.md)提供正例、反例和空白结对记录。无需真实账号或模型调用。
4. [实测与第一次失败](../evidence/project/stages/v5-comprehensive-review-20261216/README.md)包含同条件对照、命令、退出码、截图和回归。先看完整结果，再读单个通过项。
5. [课程要求与评阅结论](review/course-check.md)逐条注明可判定范围、尚需谁提供证据，以及怎样核对评价器本身。

[最终导出与复核记录](../evidence/project/stages/v5-comprehensive-review-20261216/portable.md)对应 578 个文件全部与 Git 原件一致的源码包。本次完整离线运行使用 466 个输入。810 项 Python 测试通过，另有 496 个子测试通过及 1 条依赖弃用警告。8 项有限主张通过。需要复核这次运行时，在同一版本的完整检出根目录执行以下命令。便携包不含历史记录，按复现说明重新采集即可。

```powershell
python -B -m evaluation.current evidence/project/stages/v5-comprehensive-review-20261216/automated/portable --expected-sha256 4a9f86b4fdda9512430900c8b4e9fc8895fec1264c0bbaa7c97bc2def58627bd
```

请从已核实的 Git 提交读取上方摘要。它只用于核对文件与来源的一致性，无法证明执行人身份。完整日志中的第 265 行对应 DQ-02，第 717 行对应迁移与恢复副本。使用模拟伙伴、合成玩家和临时数据库。本阶段未收集真人样本、未取得外组结论或发布认可。

## 12 月 9–10 日交付记录


《逃离校园实验室》由用户本人开发，AI 参与实现、检查及材料整理。12 月 9–10 日的 `main` 增加难度标签、共享挑战快照隔离和便携启动，并同步契约及跨平台测试。外部复审基线为 `f8bfa11`。当时交付的自动运行见[实际结果](../evidence/project/stages/course-review-current-20261210/README.md)，共享玩法的本人检查见 `eea8e97` 归档。

### 单项复现

在仓库根目录使用已安装 [Python 锁定依赖](../backend/requirements.lock.txt)的解释器。下列命令检查共享挑战的难度快照隔离，使用仓库合成夹具和 pytest 临时数据库。

```powershell
python -m pytest -q tests/v5/test_difficulty_calibration.py::test_dq02_live_recalibration_during_active_shared_challenge
```

预期 1 项通过。先开赛的玩家保留旧快照，后开赛的玩家拿到新版本，关卡定义和旧尝试记录可以对照。 [快照规约](v5-difficulty-calibration-protocol.md#33-并发时序保证玩家-a-挑战中--后台升版-110--玩家-b-加入--玩家-a-结算) · [测试入口](../tests/v5/test_difficulty_calibration.py) · [12 月 10 日验证日志](../evidence/project/stages/course-review-current-20261210/automated/pytest-fixture-recheck.txt)

### 12 月 10 日外部复审核对（历史基线）

| 外部复审发现 | 当前核对结论 | 凭据 |
|---|---|---|
| 生成结构有限，难度缺少真人数据 | 四种单链变体仍是当前结构边界。DQ-01 区分 9 格自动结构、18 条合成算例和待采集的真人样本 | [结构选择](../backend/app/domain/structure_variants.py#L61) · [难度报告](../evidence/project/stages/course-review-current-20261210/automated/difficulty.json) |
| 旧登记摘要漂移 | 以 `f8bfa11` 的 Git 文件字节复算，71 项中 29 项不同。11 月 2 日 C1–C3 结论绑定原源码与证据 | [历史评价登记](../evaluation/v5/registration.json) · [摘要核对](../evidence/project/stages/course-review-current-20261210/automated/repository-audit.json) |
| 生成任务缺少全局限额 | 现有事务限制全局 2 个、每账号 1 个在途任务。进程重启时在途任务仍会中断，并按阶段留下失败或未知状态 | [并发和重启处理](../backend/app/storage/v5.py) |
| V2 契约检查退出 2 | 复审命令漏传必填的 `--output`。按正常入口执行退出 0，核查 26 条路由和 196 个生成状态 | [检查入口](../contracts/v2/check_contracts.py) · [实际结果](../evidence/project/stages/course-review-current-20261210/automated/contract-v2.json) |
| 测试依赖证据目录，部分断言太宽 | 原空字符串断言改为检查 `PRECONDITION_FAILED`。当前 pytest 从本地夹具读取输入，定向检查在省去历史证据目录的临时源码副本运行。Windows 导出引起的夹具换行问题已通过原始字节复测 | [测试夹具与来源](../tests/v5/fixtures/review-fixtures.md) · [运行范围](../evidence/project/stages/course-review-current-20261210/README.md) |
| 历史手绘包存在重复图片 | 逐字节相同的副本共 85 份、约 157 MiB。制作包、验收路径及运行资源均可按清单核查 | [文件对应表](../evidence/project/stages/course-review-current-20261210/automated/art-duplicates.csv) · [历史手绘包验收](../output/art-concepts/asset-pack/accepted.json) |

## 建议阅读顺序

先看[项目首页](../README.md)和[当前状态](../STATUS.md)，再按下表阅读。对应课程的“意图 → 问题定义 → Specification → Plan/Tasks → Harness → 实现与证据”，每一环均提供可查看的版本化材料。

| 课程要求/表单项 | 仓库材料 | 可以核查什么 |
|---|---|---|
| 需求、问题定义 | [正式构建计划](v5-build-plan.md)、[共享扩展计划](v5-sharing-leaderboard-plan.md) | 需求来源、为什么做、用户流程、范围与不做项；计划不等于执行证明 |
| 可验证规约 | [基础SPEC](SPEC.md)、[正式计划验收矩阵](v5-build-plan.md)、[API合同](../contracts/v2/README.md)、[路由](../contracts/v2/routes.json)、[Schema](../contracts/v2/api.schema.json) | 稳定需求、规则、状态与失败条件，接口类型和隐私边界 |
| ADR、前置研究与取舍 | [DECISIONS](../DECISIONS.md)、[正式计划ADR与修订](v5-build-plan.md)、[结构设计专项](../review/findings/v5-structure-diversity.md) | 为什么采用程序合法骨架、AI内容变化、规则操作说明；代价与有限多样性 |
| 项目级Harness | [AGENTS](../AGENTS.md)、[观测与评价约定](v5-evaluation.md)、[检查入口](../scripts/check_v5.py)、[证据工具](../scripts/evidence_hub.py) | 文件归属、工具与权限、定向验证、日志/证据来源及付费约束；双层Harness设计见正式计划 |
| Global / Plan / Tasks | [PLAN](../PLAN.md)、[STATUS](../STATUS.md)、[正式计划任务卡](v5-build-plan.md)、[共享分阶段依赖](v5-sharing-leaderboard-plan.md) | 总目标、依赖、文件归属、验收条件、实际完成及剩余范围 |
| 可执行代码与评测证据 | [后端](../backend/app/)、[前端](../frontend/src/v5/)、[测试](../tests/v5/)、[固定证据入口](../evidence/project/README.md)、[全部阶段索引](../evidence/project/index.json) | 代码、实际测试入口、运行结果/退出码、截图、失败与修复、真人反馈 |
| 其他：数据/训练说明 | [V5工程实验](../experiments/v5/README.md)、[评价器](../evaluation/v5/README.md)、[历史实验目录](../experiments/) | 使用有限合成数据与真实样本；本项目没有声称训练或微调模型，无需虚构训练材料 |

## 历史阶段的实际证据

2026-11-25 [对抗组反馈改进与验证记录](../evidence/project/stages/course-review-improvements-20261125/README.md)汇集旧评价字节校验、排行榜对照和两项定向测试。同行复现入口见[同轮读档保留挑战计时](peer-sharing-check.md)。

| 当前判断 | 界限与归属 | 核查入口 |
|---|---|---|
| 功能范围 | 同一本机服务的桌面玩法。共享是固定关卡和独立会话，作者可参榜。新谜题、多用户同时推进一局、公网和手机均未纳入。 | [已接受范围](../PLAN.md#已接受的范围)、[共享规则](v5-sharing-leaderboard-plan.md#目标与边界) |
| 谁批准变更与冲突怎么处理 | 用户确认范围和付费授权，Main 维护规格与决策。接口与规则由规格合同裁定，证据冲突查版本、执行范围和实际观察。适用范围冲突时暂停受影响任务。 | [正式计划的裁决来源](v5-build-plan.md#8-source-of-truth--host--visibility)、[决策顺序](../DECISIONS.md)、[当前编号](v5-review-identifiers.md) |
| 本机数据风险 | Main 处理迁移与保留证据，涉及玩家恢复时由数据所有者确认。回退前保留升级库和日志，验读隔离备份。 | [共享升级恢复](v5-sharing-recovery.md) · [具名合成库演练](../evidence/project/stages/course-review-recovery-20261126/README.md) |
| 结算与成本风险 | 轮次成绩和回执同事务，查榜从完赛记录得出。真实模型调用由用户先授权额度，预算与用量不明时按原门控处理。 | [排行榜 ADR](v5-sharing-ranking-adr.md)、[AI 与评价的观察范围](v5-evaluation.md) |

| 主题 | 自动执行/评价 | 本人核验及范围 |
|---|---|---|
| 共享与排行榜 | [交付](../evidence/project/stages/v5-sharing-leaderboard/reviews/delivery.md)、[独立QA](../evidence/project/stages/v5-sharing-leaderboard/reviews/qa.md)、[阶段元数据](../evidence/project/stages/v5-sharing-leaderboard/stage.json) | [11月5日原话、9张不同原图及10附件来源](../evidence/project/human-reviews/v5-sharing-leaderboard/round-01/review.md)：同轮读档继续计时、跨轮练习、排行及取消后的访问等；未自动扩为整版接受 |
| 账号与私有数据隔离 | [API及桌面检查](../evidence/project/stages/v5-login-usernames/reviews/qa.md) | [错误密码拒绝、跨账号关卡/存档隔离及本人截图](../evidence/project/human-reviews/v5-login-usernames/round-01/review.md) |
| Key临时使用及清空 | [专项实际结果](../evidence/project/stages/v5-key-safety/reviews/qa.md) | [本人反馈及自动辅助图来源](../evidence/project/human-reviews/v5-key-safety/round-01/review.md)，自动图不冒充本人截图 |
| 生成可靠性 | [六次获批真实样本](../evidence/project/stages/v5-generation-reliability/evaluation/real-summary.json)、[交付边界](../evidence/project/stages/v5-generation-reliability/reviews/delivery.md) | [本人定性反馈](../evidence/project/human-reviews/v5-generation-reliability/round-01/review.md)；六次成功不外推总体成功率 |
| 美术/主题与UI | [手绘重建](../evidence/project/stages/v5-handpainted-rebuild/reviews/delivery.md)、[五主题变化扩充](../evidence/project/stages/v5-theme-variation/reviews/delivery.md)、[无需服务的图集](../美术图集.html) | [画风局部反馈](../evidence/project/human-reviews/v5-handpainted-rebuild/round-02/review.md)，五主题整体接受尚未明确 |
| Evaluation与Observability | [标准/观测设计](v5-evaluation.md)、[工程实验原结果](../evidence/project/stages/history-v5-engineering/automated/experiments/result.json)、[有限C1–C3实际真实评价](../evidence/project/stages/v5-conservative-recovery/reviews/execution.md) | [本人接管原话](../evidence/project/human-reviews/v5-current-evaluation/round-01/review.md)；真实评价为11月2日固定源码范围，不覆盖后续共享实现 |

## 如何理解证据

- `evidence/project/stages/` 是分阶段结果入口，`human-reviews/` 单独存本人原话及来源。旧 `evidence/upgrade/`、`evidence/qa/`、`experiments/`、`evaluation/` 和 `review/` 继续保留。旧评价两份清单按固定摘要对应的原字节存入 Git，登记及程序固定的摘要保留。
- 同一阶段可能先失败再窄补成功；原退出码、运行时间与源码范围保留，不能拼成一次新全套通过。自动截图、用户截图、合成夹具及真实模型样本分别标注。
- 11月2日的真实评价通过记录只覆盖当时的三个 Claim。11月25日的两项定向检查范围见[复评改进记录](../evidence/project/stages/course-review-improvements-20261125/README.md)。
- 精简前的首页、完整计划及状态正文在[原文归档](history/repository-notes-20261111/README.md)，源提交及逐字节校验信息可查；[DECISIONS](../DECISIONS.md)及所有阶段证据未删除。Git本身保留完整81个开发提交。
- 当前仍无整版发布tag、公网部署、真实同伴/教师签字或评分。需要对抗组实验时，已有工程实验和负例可作为材料；两组实际合作过程尚不能预填完成。
