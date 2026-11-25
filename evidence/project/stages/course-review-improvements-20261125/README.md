# 课程复评改进与验证

2026-11-25，以评阅提交 `0945983` 为基线，补齐对抗组所指出的材料和恢复缺口。产品使用原方案，结对复现保留真实待核验状态。

| 改进 | 证据与结果 |
|---|---|
| 旧评价信任根 | 按 `evaluation/trust.py` 已固定的摘要恢复两份清单的 CRLF 原字节，并为它们关闭 Git 换行转换。[字节验证](automated/checkout-and-archive.json)分别记录了旧提交、暂存树、全新检出目录和 Git 生成的 ZIP 中的结果。V5 的 17 个固定摘要继续匹配。 |
| 路由与引用 | [接口说明](../../../../contracts/v2/README.md)对应现行 25 条业务路由，列出新增 5 条。修正合同检查器中写死的 20 条，[合同检查](automated/contract-check.json)通过 25 条精确绑定，验证 196 个生成状态投影。风险假设、A 类验收和基础 SPEC 用例见[编号对照](../../../../docs/v5-review-identifiers.md)，[静态核对](automated/checkout-and-archive.json)验证当前编号引用。 |
| 榜单 ADR | [相同负载对照](automated/ranking-comparison.json)两组实际响应一致，派生榜单读得更快，额外写入和恢复职责见[决策说明](../../../../docs/v5-sharing-ranking-adr.md)。测量范围为内存 SQLite。 |
| 共享恢复 | [恢复步骤](../../../../docs/v5-sharing-recovery.md)与[复制工具](../../../../scripts/restore_v5_sharing_backup.py)验证升级前快照、拒绝覆盖、保留原存档数据和隔离重升后的读取。 |
| 结对与评阅入口 | [结对复现说明](../../../../docs/peer-sharing-check.md)给出一个定向节点。[评阅索引](../../../../docs/TEACHER-REVIEW.md)汇总范围、裁决来源和风险。 |

本轮用现有 Python 3.14.7 运行[命令记录](automated/runs.json)，均退出 0。[定向测试输出](automated/targeted-tests.txt)有两项通过，分别是共享读档和迁移恢复。保留测试框架自身的弃用提示，证据文本去掉了本机用户目录前缀。恢复演练实际使用临时数据库，未执行玩家库切换、旧版 UI、浏览器、构建或模型调用。[外部复现记录](../../human-reviews/course-review-improvements-20261125/round-01/review.md)待同伴或教师提交。
