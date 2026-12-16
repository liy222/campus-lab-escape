# 验收与假设编号对照

12 月 16 日增量使用 [CR-01 至 CR-05](v5-comprehensive-review.md)。外部复审中的 DEF-01 至 DEF-17 是问题号，CR 是本组工作项。[FP-DIFF-01](v5-difficulty-calibration-protocol.md) 下 DQ-01 检查分档与样本口径，DQ-02 检查共享挑战快照。SHARE 是本轮对既有 RANK-01/02 的计时与最佳成绩抽样，RECOVERY 对应 COMPAT-01 的恢复副本。K1–K6 是检查器校准用例，不能代替产品通关结果。

现行 [V5 构建计划](v5-build-plan.md) 用 `V5-ASM-01` 到 `V5-ASM-04` 表示假设，用 `V5-CASE-A01` 到 `V5-CASE-A08` 表示 A 类验收。共享扩展的 `SHARE`、`RANK` 与 `COMPAT` 编号沿用其[实施规格](v5-sharing-leaderboard-plan.md)。

| 原短号所在材料 | 新引用写法 | 原义示例 |
|---|---|---|
| V5 构建计划的基线与假设段 | `V5-ASM-01` 至 `V5-ASM-04` | 原 A02 是素材适用性假设 |
| V5 构建计划的验收表及其历史执行证据 | `V5-CASE-A01` 至 `V5-CASE-A08` | 原 A02 是内容安全验收，原 A01 是账号隔离验收 |
| [基础 SPEC 的验收映射](SPEC.md#需求与验收追踪)及其历史证据 | 在新文档写「基础 SPEC A01–A28」 | 基础 A02 属三房间人工通关相关验收 |

按原文件及所在章节解释旧报告的短号。原报告、可信登记、脚本内部用例 ID 和验收含义继续按其版本读取。

## 本次离线判断与证据对照

适用 `campus-offline-2`。每行都是有限结论，具体节点以[评价器中的清单和判定条件](../evaluation/current.py)为准。[读回登记](TEACHER-REVIEW.md)后按 `assessment.json` 的 `log_lines` 查同目录 `pytest.txt`。V5-C1 至 C3 沿用原业务问题，判定器、时点与旧模型评价分开记录。

| 编号及所属任务 | 触发与判据 | 对照输出 |
|---|---|---|
| V5-C1 · CR-01 | 同一批固定输入的 9 个正例与 20 个反例分别应准入或按原因拒绝 | `C1-admission-affected.json` |
| V5-C2 · CR-03 | 非所有者的受测私有资源请求应拒绝，原账号状态不变 | `C2-observations.json` |
| V5-C3 · CR-03 | 恢复各时点的合法存档。校验和错误时应返回 409，当前状态摘要不变 | `C3-moments.json`、`C3-bad-checksum.json` |
| DQ-01 · CR-02 | 按确定性数据核对 9 格结构、18 个算例、同房基准与跨批过滤 | `difficulty.json`、`batch-calibration.json`、`batch-repeats.json` |
| DQ-02 · CR-02 | 挑战期间重校准，旧轮保持旧版本和时间，新轮绑定新版本 | `difficulty-change.json` |
| SHARE · CR-03 | 计时继续、重复结算只计一次、更慢成绩不覆盖、同分排序稳定 | `sharing-results.json` 的连续计时与 `rank-best` 记录 |
| RECOVERY · CR-03 | 升级备份复制到新目标，拒绝覆盖，复核会话及两个旧档，重迁后核对空大厅 | `sharing-results.json` 的 `migration-recovery-copy` |
| K1–K6 · CR-05 | 命中反例不得误判通过，缺依据不下结论，合法豁免与未批准豁免区分 | `calibration-cases.json` 的 7 个合成观察 |

CR-04 桌面结果单独记录在[浏览器与构建记录](../evidence/project/stages/v5-comprehensive-review-20261216/README.md)，不计入上述八项。
