# 12 月 16 日全仓复审 · 实际结果

**最终提交使用[逐文件核验的源码包和复测登记](portable.md)。** 下方 `automated/current/` 为首次完整通过的版本 `ee52699a`，浏览器、工程实验和原失败证据仍对应各自运行。后续只改了评阅包导出、检查器及说明。


[复现说明](../../../../REPRODUCE.md) · [17 项处置](../../../../docs/v5-comprehensive-review.md) · [当前判断](automated/portable/assessment.json) · [课程对照](../../../../docs/review/course-check.md) · [本人试玩与历史记录](../../human-reviews/v5-comprehensive-review-20261216/round-01/review.md)

基线 [932ea69](https://github.com/liy222/campus-lab-escape/commit/932ea6971ccef6877e740a700269ca1cdfc3e099)。本轮交付的 Python 自动检查在去掉 Git 元数据和历史证据的独立源码包中进行。操作人为项目方使用的 Codex，独立复核为另一个 Codex 检查角色。该批自动检查未使用真人样本或外部模型，费用 0。发布与同伴签署均未发生。

## 轻量检出与本人试玩

在 `738c003` 上[实测轻量检出](automated/light-checkout.txt)并核对便携包和 8 项已有结论。随后用 `python -m scripts.run_v5 --dev --database <独立副本>` 启动，开发者本人通过 Edge 试玩。标签页自动截图和副本服务均已停止，两个进程退出码均为 0。原库及附属文件的大小、修改时间和 SHA-256 前后一致。没有付费调用。

在仓库根目录可用以下命令核对[同关两次真实成绩](../../human-reviews/v5-comprehensive-review-20261216/round-01/playtest.json)的分组。轻量检出先按[说明](../../../../README.md#轻量获取)补充真人材料。输出文件须使用未占用的新路径。

```powershell
python -B scripts/import_human_playtest.py --input evidence/project/human-reviews/v5-comprehensive-review-20261216/round-01/playtest.json --output output/playtest-local/check-replay-cohorts.json
```

本次导入检查退出 0，未写数据库。结果为 `total_input_records=2`，`levels[0].cohorts.author.records=1`，`levels[0].cohorts.repeat.records=1`，`levels[0].sample_size=0`，`levels_calibrated=0`。这两次使用同一玩家代号。未附外部签署清单，导入状态保留为 `imported_unverified`。外部攻略使用情况未采集，不从默认字段推断。原离线评价和得分未变。

## 先核查两项事实

- **挑战中变更难度**。见[日志第 265 行](automated/current/pytest.txt)与[两名玩家的观测](automated/current/difficulty-change.json)。同一关卡先后开局的难度快照为 1.0.0、1.1.0，完赛仍对应各自版本。45 秒和 50 秒来自受控时钟。此处的快照版本与算法版本含义不同。
- **升级与恢复**。见[日志第 717 行](automated/current/pytest.txt)与[逐项结果](automated/current/sharing-results.json)。查找 `migration-recovery-copy`，可核对拒绝覆盖、两个存档与备份一致、会话一致、再次升级后两档可读及大厅为空。只在临时 SQLite 演练。真实账号数据未对此操作。

## 操作与证据

在已安装依赖的 Windows 环境运行。完整命令和用时见链接内的运行登记、日志、构建记录及浏览器运行 ID。表中输出目录均使用各自新路径。Python 3.14.7、Node 24.17。模型和玩家时间按各记录注明的来源区分。

| 实际入口与终态 | 可核对的结果 |
|---|---|
| `python -B tests/v5/run_current_evidence.py --execute --full --output <新目录>`，首次 1，修正后 0 | [首次日志](automated/first-run/pytest.txt)、[首次判断](automated/first-run/assessment.json)。最终 [810 通过、496 个子测试通过](automated/current/pytest.txt)，535.88 秒，1 条 Starlette 使用 httpx 的依赖弃用警告。[登记](automated/current/run.json)覆盖 466 个输入 |
| `python -B -m evaluation.current <结果目录> --expected-sha256 <独立摘要>` | [7 次结果](automated/evaluator-replay.json)，原输入两次 0，缺依据的对照 2，已绑定反例 1。[校准 K1–K6](automated/current/calibration-cases.json)含一个未获批准的例外分支 |
| `python -B -m contracts.v2.check_contracts --output <新文件>`，0 | [最终核对](automated/contracts-final.json)验证 26 条路由、196 个生成状态及生成物可复算。[早期运行](automated/contracts.json)单列，漏传输出参数仅属命令行退出 2 |
| `npm.cmd --prefix frontend test` 与 V5 `npm.cmd --prefix frontend run build`，各 0 | [16 项前端单测](automated/frontend-tests.txt)和[一次 TypeScript 与 Vite 构建](automated/desktop-build.txt)。Phaser 主块约 1,388 kB，gzip 约 372 kB，进入场景时仍有加载成本 |
| `node tests/v5/run_sharing_browser.mjs`，0 | [111 个观察](automated/desktop/sharing.json)涵盖 1280×720、1920×1080、186 张 WebP 解码、初始加载和共享计时流程。[第一次运行](automated/desktop/sharing-first.json)保留原时点，未合并计数 |
| `node tests/v5/run_key_safety_browser.mjs`，首次 1，修正后 0 | [首次失败](automated/desktop/key-first-failure.json)使用过期的用户名选择器，[修正检查器](automated/desktop/key-first-fix.json)后[最终 11 项](automated/desktop/key.json)覆盖 45 个响应，未读 0，无外部请求。仅合成凭据 |
| `node tests/v5/run_playtest_sheet.mjs`，0 | [匿名记录表模拟操作](automated/playtest-sheet.json)含保存 2 条、自动识别重复、撤销、导入，0 网络和数据库写入 |
| `python -B -m experiments.v5.compare_circuit_witness` 与 `python -B -m experiments.v5.compare_sharing_rank_storage`，各 0 | [固定线路 11 对计时](automated/e1-circuit.json)、[榜单两种规模各 21 对查询](automated/e1-ranking.json)。[采用与保留理由](../../../../DECISIONS.md) |

`ee52699a` 离线运行登记的 SHA-256 为 `cc9054812149f5c96f813bcd759c153bd4c8b835297666576eaf4982e5f2c1a5`。来源为候选文件树 `65354457d9ffb408aefcdf68865e083c0d163864` 导出的独立源码，提交后仍可按登记的输入逐项核对。Git 树标识只描述当时的工作快照。复核用同一提交的文件和上方登记，不要求拉取中间树。只读核对不刷新历史评价。

## 首次失败、反例及修复

1. 首轮 804 通过、2 失败。缓存启用后，检查器仍强制每次重新提取特征。改为核对事务提交后的实际校准行为。内部 500 日志也缺少能定位处理入口的路由信息，现保留路由模板、异常类别与调用位置，不记原始请求数据。另修复经典测试会在临时源码包目录生成预算库的问题。复查后包内无 SQLite 文件。[定向复查](automated/repair-checks.json)和完整复测分别记录，不能相加。
2. [独立反例](automated/independent-regressions.json)发现自制合成功能日志可在未提供独立摘要时被接受，另有仅一人通关的简单组能抬高另一档置信度。修复后前者证据不足，后者不提供时间基准，普通档由高降至中。[样本观察](automated/current/batch-calibration.json)和[跨批去重](automated/current/batch-repeats.json)均为合成数据。
3. 第一次重测排行榜时实验夹具缺少 `metadata_json`，以 `KeyError` 中止。两边使用相同元数据后才开始有效对照。首次测试和修复后的计时不混用。
4. 运行目录中的截图按自动来源选存 [经典场景](automated/desktop/classic-1280.png)、[生成场景](automated/desktop/generated-1280.png)、[排行榜](automated/desktop/leaderboard-1920.png)、[密钥清空](automated/desktop/after-success-key-cleared.png)。日志中的其他截图名为本地执行时的输出名。后续本人实玩时的自动截屏另存于[真人记录](../../human-reviews/v5-comprehensive-review-20261216/round-01/review.md)。

## 文件覆盖与历史路径

[基线清单摘要](automated/baseline-audit.json)对应 15,175 个 Git 文件。扫描以版本控制的对象为准，遍历字节、格式、路径和引用，不能证明每一行都没有逻辑缺陷。11 月 2 日旧登记在此次起点的 71 项中有 31 项差异，旧结论仅在原范围引用。[运行图编码前后清单](automated/web-art.json)与[原图固定版本](https://github.com/liy222/campus-lab-escape/tree/932ea6971ccef6877e740a700269ca1cdfc3e099/frontend/public)可核对 186 张图片。

[候选扫描](automated/candidate-audit.json)逐个读取当时索引中的 15,259 个文件，核对 631 处当前入口链接、14 个锚点和 367 个运行图引用。[检查过程](automated/scan-history.json)列明前两次未通过的原因。扫描结果文件与本段随后加入，避免把自身摘要写进自身。三份超大 `big.json` 为早期 T26 读取边界的负向夹具，按历史原件保留。

保留原始归档后有 **239 处** 旧相对引用不能在当前副本直接打开。[逐条历史映射](automated/archive-resolutions.json)列出另一路径、提交和 Git 文件对象。它们均已定位，旧文件原字节未改。

- 231 处来自[根文档原文归档](../../../../docs/history/repository-notes-20261111/README.md)，按原根目录版本 `eea8e97` 读取。
- 2 处来自移入证据目录的评价说明，使用[项目证据说明](../../README.md)和[来源索引](../../HISTORY.md)。
- 6 处引用 5 张早期概念图。固定版可查看 [R1](https://github.com/liy222/campus-lab-escape/blob/cfef8346bda13f152b2bca01c8d94d71f3bebd34/output/art-concepts/r1-night-lab-v3-details.png)、[R2 断电](https://github.com/liy222/campus-lab-escape/blob/cfef8346bda13f152b2bca01c8d94d71f3bebd34/output/art-concepts/r2-equipment-power-off-v1.png)、[R2 通电](https://github.com/liy222/campus-lab-escape/blob/cfef8346bda13f152b2bca01c8d94d71f3bebd34/output/art-concepts/r2-equipment-power-on-v1.png)、[R3 通电](https://github.com/liy222/campus-lab-escape/blob/cfef8346bda13f152b2bca01c8d94d71f3bebd34/output/art-concepts/r3-control-room-v1.png)、[R3 断电](https://github.com/liy222/campus-lab-escape/blob/cfef8346bda13f152b2bca01c8d94d71f3bebd34/output/art-concepts/r3-control-room-power-off-v1.png)。
