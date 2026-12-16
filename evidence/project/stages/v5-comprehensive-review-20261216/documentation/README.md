# 文档归位与原件核对

**2026-12-16 · 仓库维护**　确认历史记录仍可查，现行入口只指向适用的版本。检查对象是已纳入 Git 的文件。私人数据、未跟踪的个人材料和项目外的结对评分不进入本表。

## 改了什么

- [协作规范](../../../../../AGENTS.md)从 738 行压缩为 29 行。原先的调度、停启、测试与授权记录仍可在[完整原文](../../../../../docs/history/document-roles-20261216/AGENTS.original.txt)中查到。
- [计划](../../../../../PLAN.md)负责目标与验收，[状态](../../../../../STATUS.md)负责实际结果和限制，[技术决定](../../../../../DECISIONS.md)负责取舍。[交付入口](../../../../../release/README.md)区分旧版和 V5，登录、环境及恢复步骤按当前代码说明。
- [教师索引](../../../../../docs/TEACHER-REVIEW.md)保留单项复现和历史核查链接。旧报告和旧实验按[文档导航](../../../../../docs/DOCUMENT-MAP.md)区分。11 份文档全文与 [35bbd8c 的 Git 原始字节](../../../../../docs/history/document-roles-20261216/README.md)相同，按文件校验。

## 证据保留情况

下表从 `932ea69` 比较到本次维护的暂存树，使用路径和 Git 对象号核对。[分基线原始结果](preservation.json)另列 `eea8e97`、`87e2f69`、`35bbd8c`，按前缀统计，行数不可相加。

| 原目录 | 原文件数 | 结果 |
|---|---:|---|
| `evidence/` | 11,197 | 原路径全部存在。11,195 个字节完全相同，只有固定入口 README 与 index.json 在产品复审阶段更新 |
| `evidence/project/human-reviews/` | 52 | 原反馈与附件全部相同，已包含在上一行 |
| `experiments/runs/` · `evaluation/runs/` · `review/` | 2,559 · 167 · 96 | 全部相同 |
| `release/archives/` · `docs/history/` · `evaluation/trusted/` | 162 · 5 · 17 | 原文件全部相同 |

从整理前的 `35bbd8c` 单独比较，原有证据、索引和登记文件无删除或改写。两次早期检查遇到与预期不同的旧变动，因此将 Git 历史和本轮范围分开列明。

1. [87e2f69](https://github.com/liy222/campus-lab-escape/commit/87e2f69) 将两份旧清单恢复到对应摘要的换行格式，归一换行后与合并版相同。[0fb00b8](https://github.com/liy222/campus-lab-escape/commit/0fb00b83f4b4e731f03753ddaaf77fbea6fa7de1) 调整早期配置、登记与换行兼容。9 条证据的路径和原始摘要未变，原来源集合、运行登记及主张保持一致。
2. [d7ca656](https://github.com/liy222/campus-lab-escape/commit/d7ca656b2c5ffdaaa3de1007f70ffc13e916a0f7) 早于复审基线。它从 `output/art-concepts/` 移除了 99 个 PNG 路径。核对[原提交](https://github.com/liy222/campus-lab-escape/tree/cfef8346bda13f152b2bca01c8d94d71f3bebd34/output/art-concepts)后，85 处可复用已有备份，另外 14 个路径对应 10 份不同图像，已从 Git 取回本地。[文件来源与摘要](artwork-sources.json)中的 location 相对维护者本机备份目录，读者可用 source 提交和 original_path 从 Git 读取。
3. 从 `932ea69` 到复审版移出的文件只有 186 张运行 PNG。逐张核对原图备份与 WebP 摘要，均符合[原始转换清单](../automated/web-art.json)。[运行原图](https://github.com/liy222/campus-lab-escape/tree/932ea6971ccef6877e740a700269ca1cdfc3e099/frontend/public)仍可按固定版本获取。

## 本次检查与复核方式

- `git ls-tree -rz` 与 `git cat-file blob` 比对原路径和对象。初查使用“所有旧版本文件均无差异”的假设，在历史美术删除和评价配置差异处分别退出 1。定位并列明上述变动后按版本核对，退出 0。
- `python -B tools/check_document_roles.py --revision HEAD` 用于提交后复核。本轮使用 `git write-tree` 对应的暂存树，22 个现行入口没有命中已列警告，11 份归档全部匹配，退出 0。旧版 6 份问题文档均能触发提示。警告只提示人工复查，不调整成绩。
- 对照既有便携包的 578 个成员和暂存的 Git 对象，全部相同。按[固定摘要命令](../../../../../docs/TEACHER-REVIEW.md#本次提交的查证入口)复核既有登记，466 个受检输入匹配，退出 0。[原运行](../portable.md)保持原时点。此次文档整理未重跑游戏、构建、浏览器或模型。
- 结果文件记录的树在加入本说明和核对结果前生成，避免自引用。旧相对地址与初始测试夹具见[原阶段记录](../README.md#文件覆盖与历史路径)。

[全仓静态检查](static-check.json)在加入该检查结果前运行，退出 0。扫描 15,297 个受跟踪文件，现行入口及素材未发现缺失引用。另核对 25 份文档中的 429 个本地引用、22 个固定版本引用及其他文档指向现行入口的 15 个锚点。历史目录的 239 个相对链接仍须按[来源映射](../automated/archive-resolutions.json)读取，已逐条比对相应 Git 对象。三个故意不完整的大文件负例保留。11 月 2 日登记中的 71 个源码有 35 个与本次扫描的 Git 字节不同，旧判读只适用于原版本。
