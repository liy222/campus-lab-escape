# 当前计划（2026-12-16）

## 已接受的范围

主规格为[正式构建计划](docs/v5-build-plan.md)，共享与排行榜按[扩展计划](docs/v5-sharing-leaderboard-plan.md)实施。范围为同一本地服务内的桌面玩法；继续复用后端、规则、API、AI、账号、存档与五类主题素材。当前没有新增谜题、公网、手机或社交功能的实施授权。

## 本轮交付

[全仓复审任务 CR-01 至 CR-05](docs/v5-comprehensive-review.md)依次覆盖规则和素材、校准、服务、桌面交付与证据复核。优先保证可运行、可核对和旧档兼容。变更玩法、真实模型调用和发布需另行讨论。本次要求交付[试玩表](docs/review/playtest.html)和[结对复现入口](REPRODUCE.md)，人员是否实际参加单独记录。[本阶段证据与验收状态](evidence/project/stages/v5-comprehensive-review-20261216/README.md)

## 实施进度

| 阶段 | 实际状态 | 核查入口 |
|---|---|---|
| V5生成与既有系统复用 | 已实现；可靠性阶段六个获批真实样本全部准入并领域回放至EXIT，本人定性确认改善 | [阶段结果](evidence/project/stages/v5-generation-reliability/reviews/delivery.md) |
| 桌面UI、通行语义及五主题素材 | 已实现并按阶段定向检查；五主题整体本人验收未明确 | [交付矩阵](docs/V5-DELIVERY.md)、[图集](美术图集.html) |
| 账号隔离与Key流程 | 已有必要专项和有限本人反馈，不构成整站安全认证 | [账号](evidence/project/human-reviews/v5-login-usernames/round-01/review.md)、[Key](evidence/project/human-reviews/v5-key-safety/round-01/review.md) |
| Evaluation与Observability | 观测、固定证据入口、工程实验已补齐；11月2日来源固定的C1–C3真实评价已完成 | [评价标准](docs/v5-evaluation.md)、[实际评价](evidence/project/stages/v5-conservative-recovery/reviews/execution.md) |
| 本人接管 | 本人确认停启/读档/经典入口操作及职责解释成功；无本人截图 | [原话](evidence/project/human-reviews/v5-current-evaluation/round-01/review.md) |
| 共享与排行榜 | 核心实现和必要联合验证完成；本人已确认所反馈主要流程 | [交付](evidence/project/stages/v5-sharing-leaderboard/reviews/delivery.md)、[本人记录](evidence/project/human-reviews/v5-sharing-leaderboard/round-01/review.md) |
| 11 月仓库整理 | 将81个开发提交快进合并至main；精简当前入口，原文归档，保留所有课程证据 | [维护记录](evidence/project/stages/maintenance-repository-consolidation-20261111/README.md) |

## 剩余边界

1. 五主题整体美术/玩法体验、真人难度与时长尚未全部明确接受；真实伙伴与一般叙事质量仅有历史有限样本。未获得新范围前不自行增加功能或付费采样。
2. 共享阶段本人确认仅覆盖实际反馈；个人更快最佳刷新、实际辅助次数等未据此记为本人已核验，自动结果按原范围保留。
3. 课程材料已经版本化，可按[评阅索引](docs/TEACHER-REVIEW.md)提交；老师/真实同伴评分、整版发布接受、tag及部署均未发生。

阶段内部持续实现，稳定后集中做必要验证和一次独立复核；失败只补查受影响范围。同一阶段集中使用liy222身份提交推送。每个功能大阶段交付效果入口、简短步骤与已知问题，请本人检查，不能把“继续”当作接受。仅文档/Git整理不重跑产品套件。

精简前的所有计划正文保存在[原文归档](docs/history/repository-notes-20261111/PLAN.original.md)，其历史待办按当时时点理解；[决策记录](DECISIONS.md)和原阶段证据保持原位置。
