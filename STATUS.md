# V5 当前状态

**本机桌面开发候选，代码基线 [35bbd8c](https://github.com/liy222/campus-lab-escape/commit/35bbd8c055719dc25f13edb99dc8cd5cdfd0e2a2)。** 本页只概括可交付范围、证据和限制。查看[运行方法](README.md#本地运行)、[课程评阅入口](docs/TEACHER-REVIEW.md)或[历史材料位置](docs/DOCUMENT-MAP.md)。

## 能使用的功能

- 经典三房关卡，五种校园主题生成，账号、私人进度、多时刻存档、免费分级提示和可选 AI 伙伴。
- 同一服务内主动发布关卡、独立挑战和分关排行榜。服务端连续计时，同轮读档保留计时与已用辅助，跨轮读档进入练习。
- 显示规则难度与有条件的校准结果。挑战进行中使用开赛时的难度版本。登录页手动输入用户名和密码。
- 支持 1280×720 和 1920×1080 桌面操作。运行图片采用 WebP。四种顺序结构、四类谜题和美术候选可重复。

## 最近一次有记录的验证

| 对象 | 已有结果 | 证据范围 |
|---|---|---|
| 便携源码与离线检查 | 578 个文件与 Git 原件一致，466 个受检输入。810 项测试及 496 个子测试通过，1 条依赖弃用警告，8 项限定检查通过 | [导出、核验与日志](evidence/project/stages/v5-comprehensive-review-20261216/portable.md) |
| 桌面和密钥界面 | 两种桌面尺寸 111 项观察和密钥专项 11 项观察通过 | [阶段报告，含先前失败与修复](evidence/project/stages/v5-comprehensive-review-20261216/README.md)，使用模拟服务与临时数据 |
| 本人共享检查 | 11 月 5 日确认发布与查看、同轮读档计时、排行榜、跨轮练习和取消共享后的入口 | [本人原话及截图](evidence/project/human-reviews/v5-sharing-leaderboard/round-01/review.md)，没有据此认定刷新最佳和辅助次数已由本人核验 |
| 本人实玩 | 12 月 16 日在 Edge 复玩雨夜天文社三房普通关卡，3:52.903 通关，评级 S，副本榜第 1，主观难度 2/5 | [历史与本次截图、两次成绩和本次操作记录](evidence/project/human-reviews/v5-comprehensive-review-20261216/round-01/review.md)。成绩留在试玩副本，原玩家库未改 |
| 轻量获取 | 在 `738c003` 实测检出文件约 51.52 MiB，覆盖原便携包 578 个文件 | [获取方法](README.md#轻量获取)及[原件核对](evidence/project/stages/v5-comprehensive-review-20261216/automated/light-checkout.txt)，完整评分证据原位保留 |

自动检查和个人体验各自对应原运行和源码。此次另做轻量检出、旧证据核对、本人试玩与匿名记录导入检查，未重跑全套测试、构建或付费请求。

## 尚未确认的范围

- [匿名试玩](docs/review/playtest.html)和[同伴复现](docs/review/peer-record.md)入口可用。同一人的作者通关与复玩分开记录，独立首玩样本不足，尚无本次外组复现结论。
- 真实生成与模型评价只有[历史有限样本](docs/TEACHER-REVIEW.md#历史阶段的实际证据)。未确认任意主题生成成功率、一般叙事质量或五主题整体真人验收。
- 整版仍待本人检查，没有教师签署、V5 发布标签或公网部署。运行数据和密钥留在本机，不随代码交付。
