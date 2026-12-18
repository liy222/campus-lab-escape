# 文档导航

第一次运行请从[项目首页](../README.md)开始，评阅课程交付请看[教师索引](TEACHER-REVIEW.md)。下面按读者要解决的问题区分现行约定、实际结果与历史材料。

## 现行入口

| 想知道什么 | 维护位置 | 怎么判断是否放对了 |
|---|---|---|
| 新对话或协作者要遵守什么 | [AGENTS.md](../AGENTS.md) | 只写长期约定、权限、分工与验证方法。某次任务的人员、日期、执行命令和回执归当次记录 |
| 要交付什么、如何验收 | [PLAN.md](../PLAN.md) · [任务卡与复审矩阵](v5-comprehensive-review.md) | 写范围、依赖和可观察条件。执行通过与否另查证据 |
| 项目现在做到哪一步 | [STATUS.md](../STATUS.md) | 标出适用版本、已知限制、最近可复核结果和证据入口 |
| 为什么选这个设计 | [DECISIONS.md](../DECISIONS.md) · [排行榜 ADR](v5-sharing-ranking-adr.md) | 记录选择、备选、代价、依据及重新考虑的条件。调度、暂停、验收回执放在阶段记录 |
| 界面、数据与接口如何配合 | [架构](ARCHITECTURE-CURRENT.md) · [共享规则](v5-sharing-leaderboard-plan.md) · [难度协议](v5-difficulty-calibration-protocol.md) · [API 合同](../contracts/v2/README.md) | 规格陈述预期，代码与运行证明实际行为。发现差异须标明涉及的版本和规则 |
| 运行、恢复或快速复现 | [运行](../release/V5.md) · [停启与经典版](V5-TAKEOVER-CHECK.md) · [恢复副本](v5-sharing-recovery.md) · [离线检查](../REPRODUCE.md) | 以仓库根目录为起点。游戏内经典关卡使用 V5 账户，独立旧版使用单独的数据库 |
| 评阅某个结论 | [编号对照](v5-review-identifiers.md) · [课程对照](review/course-check.md) · [当前检查器](../evaluation/current.py) · [实验方法](../experiments/v5/README.md) | 对照来源版本、输入、命令、退出码和实际值。文件摘要只能证明材料一致，证据内容还须支持所述结论 |
| 谁实际做过检查 | [分阶段结果](../evidence/project/stages/) · [本人反馈](../evidence/project/human-reviews/) · [结对空表](review/peer-record.md) | 日志与截图按运行记录归档。自动测试、本人口述、同伴复现和教师签署分别记录 |

## 容易混淆的版本

- **计划和需求编号**　[基础 SPEC](SPEC.md)与[最初执行计划](execution-plan.md)描述早期版本。V5 的[正式构建计划](v5-build-plan.md)保留 10 月修订背景，用[编号对照](v5-review-identifiers.md)区分早期 A 类用例、V5 假设和后续复审任务。
- **早期报告**　[10 月 6 日报告](report.md)标题里的“当前”指早期课程交付。[答辩素材](defense.md)是供本人核对的草稿。早期[实验说明](../experiments/README.md)和[证据评价器](../evaluation/README.md)分别对应 T22、T26 等当时的工作，不能据此判断当前 V5 的完成情况。
- **旧操作说明**　[11 月交付表](V5-DELIVERY.md)包含旧用户名选择器。现行工作区手动输入账号。`HANDOFF-*.md`、[调度记录](task-dispatch.md)、[旧版升级记录](../release/UPGRADES.md)和旧目录内的 `AGENTS.md` 只解释它们所在版本。
- **评价材料**　从[本轮结果与截图](../evidence/project/stages/v5-demo-experience-20261218/README.md)查看实际运行，按[当前提交核对方法](TEACHER-REVIEW.md#核对当前提交)重查。另存有[11 月历史登记](../evaluation/v5/README.md)和[12 月 16 日完整运行](../evidence/project/stages/v5-comprehensive-review-20261216/portable.md)。课程结对评价插件、游戏成绩榜和仓库离线检查各自独立。
- **历史实验**　同名 E1 在不同阶段含义不同。12 月的线路和排行榜对照看[技术决定](../DECISIONS.md)，早期实验按[原运行结果](../evidence/project/stages/history-v5-engineering/automated/experiments/result.json)解读。
- **旧批准与测试夹具**　历史付费次数只属于对应批次。`evidence/qa/` 中用于读取边界测试的指令文件和旧版归档不改变当前权限。

## 历史原文

- [11 月精简前原文](history/repository-notes-20261111/README.md)保留最初的根计划、状态与首页。该页关于 AGENTS 和 DECISIONS 位置的描述对应 11 月时点。
- [12 月整理前原文](history/document-roles-20261216/README.md)保留 11 个文件的完整内容及固定版本链接。原审批、执行过程、早期决定和交接记录均可查。
- [原始证据及美术来源核对](../evidence/project/stages/v5-comprehensive-review-20261216/documentation/README.md)列明哪些文件逐字节未变、哪些是导航更新、哪些美术文件在更早版本已有变动。历史材料的相对链接可按[历史引用映射](../evidence/project/stages/v5-comprehensive-review-20261216/automated/archive-resolutions.json)查回对应 Git 对象。

在完整检出的仓库根目录执行 `python -B tools/check_document_roles.py --revision HEAD`，可核对原文副本、现行入口和几类曾经出现的记录混用。该命令属于仓库维护，不参与产品评分。
