# V5 当前状态

**本机桌面开发候选。** 12 月 18 日在 [4f7436f](https://github.com/liy222/campus-lab-escape/commit/4f7436f454910f7ea08c6b98d7f8ae1dcde4b511) 基础上增加[免密钥示例](README.md#免密钥试玩)，改进物件操作、资料名称和共享状态。查看[运行方法](README.md#本地运行)、[课程评阅入口](docs/TEACHER-REVIEW.md)或[历史材料位置](docs/DOCUMENT-MAP.md)。

## 能使用的功能

- 经典三房关卡，五种校园主题生成，账号、私人进度、多时刻存档、免费分级提示和可选 AI 伙伴。
- 同一服务内主动发布关卡、独立挑战和分关排行榜。服务端连续计时，同轮读档保留计时与已用辅助，跨轮读档进入练习。
- 显示规则难度与有条件的校准结果。挑战进行中使用开赛时的难度版本。登录页手动输入用户名和密码。
- 支持 1280×720 和 1920×1080 桌面操作。运行图片采用 WebP。四种顺序结构、四类谜题和美术候选可重复。

## 当前提交的定向验证

已修复 Windows 双击脚本的换行与解释器选择。临时副本启动后，健康检查、首页和入口脚本均返回 200。[故障复现与修复记录](evidence/project/stages/v5-demo-experience-20261218/README.md#windows-启动修复)列出本次实际验证范围。

[实测记录、截图与命令](evidence/project/stages/v5-demo-experience-20261218/README.md)覆盖示例、账号隔离、生成与共享回归、前端构建和 Edge 两种桌面尺寸。示例从打开到通关均通过界面操作。前端 24 项测试通过，接口合同覆盖 27 条路由与 196 个可见状态。另在独立源码副本运行 18 项测试，[8 项离线判断](evidence/project/stages/v5-demo-experience-20261218/automated/launcher/assessment.json)全部通过。

12 月 18 日[本人反馈已通关](evidence/project/human-reviews/v5-demo-experience-20261218/round-01/review.md)。另按[对抗组难度校准清单](docs/TEACHER-REVIEW.md#对抗组需求-fp-diff-01)复跑 30 项测试，全部通过。独立样本上的难度预测效果仍待验证。没有重跑历史全套或调用真实模型。

## 以往版本的结果

| 对象 | 已有结果 | 证据范围 |
|---|---|---|
| 便携源码与离线检查 | 578 个文件与 Git 原件一致，466 个受检输入。810 项测试及 496 个子测试通过，1 条依赖弃用警告，8 项限定检查通过 | [导出、核验与日志](evidence/project/stages/v5-comprehensive-review-20261216/portable.md) |
| 桌面和密钥界面 | 两种桌面尺寸 111 项观察和密钥专项 11 项观察通过 | [阶段报告，含先前失败与修复](evidence/project/stages/v5-comprehensive-review-20261216/README.md)，使用模拟服务与临时数据 |
| 本人共享检查 | 11 月 5 日确认发布与查看、同轮读档计时、排行榜、跨轮练习和取消共享后的入口 | [本人原话及截图](evidence/project/human-reviews/v5-sharing-leaderboard/round-01/review.md)，没有据此认定刷新最佳和辅助次数已由本人核验 |
| 本人实玩 | 12 月 16 日在 Edge 复玩雨夜天文社三房普通关卡，3:52.903 通关，评级 S，副本榜第 1，主观难度 2/5 | [历史与本次截图、两次成绩和本次操作记录](evidence/project/human-reviews/v5-comprehensive-review-20261216/round-01/review.md)。成绩留在试玩副本，原玩家库未改 |
| 轻量获取 | 在 `738c003` 实测检出文件约 51.52 MiB，覆盖原便携包 578 个文件 | [获取方法](README.md#轻量获取)及[原件核对](evidence/project/stages/v5-comprehensive-review-20261216/automated/light-checkout.txt)，完整评分证据原位保留 |

上述历史结果仅对应当时的源码与样本。12 月 16 日的本人复玩和 11 月的作者成绩独立保留。

## 尚未确认的范围

- [匿名试玩](docs/review/playtest.html)和[同伴复现](docs/review/peer-record.md)入口可用。同一人的作者通关与复玩分开记录，独立首玩样本不足，尚无本次外组复现结论。
- 真实生成与模型评价只有[历史有限样本](docs/TEACHER-REVIEW.md#历史阶段的实际证据)。未确认任意主题生成成功率、一般叙事质量或五主题整体真人验收。
- 通关反馈只覆盖这次游玩，没有教师签署、V5 发布标签或公网部署。运行数据和密钥留在本机，不随代码交付。
