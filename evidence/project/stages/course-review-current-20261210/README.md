# 外部复审与评阅交付

外部复审以 `f8bfa11` 为基线，报告记载其执行 `pytest tests/v5 tests/api -q` 得到 722 项通过。本次由 Codex 受用户委托完成定向复核，使用该基线的临时源码副本和本次测试改动，pytest 使用临时库和合成模型。 [教师评阅入口](../../../../docs/TEACHER-REVIEW.md)

| 检查 | 实际结果和范围 | 原始记录 |
|---|---|---|
| 隔离 pytest 首轮 | 10 个模块，283 项通过、1 项失败，退出 1。导出时 Windows 换行转换改变了对抗组夹具的字节数 | [命令和范围](automated/run.json) · [pytest 输出](automated/pytest.txt) |
| 固定夹具字节后的定向复测 | 以 Windows 自动换行开启的设置重新导出，13 份夹具的字节数和 SHA-256 均匹配。夹具摘要校验和正在挑战时的难度快照隔离均通过，2 项，退出 0。首轮成功项按原记录沿用 | [复测命令和范围](automated/fixture-recheck.json) · [复测输出](automated/pytest-fixture-recheck.txt) |
| V2 接口契约 | 退出 0。核对 26 条路由和 196 个生成状态，包括可解回放、小游戏与出口状态 | [结构化结果](automated/contract-v2.json) · [执行输出](automated/contract-v2.txt) |
| DQ-01 难度检查 | 退出 0。9 格自动结构、18 条确定性合成算例，合成样例误差在一档以内的比例为 94.44%。真人小样本尚待采集 | [结构化结果](automated/difficulty.json) · [执行输出](automated/difficulty.txt) |
| Git 字节核对 | 11 月旧评价登记的 71 项源码摘要有 29 项与该基线不同。按路径确认历史制作包中有 85 份运行图的相同副本，共 164,971,956 字节。文件对应表保留制作包和运行路径 | [仓库核查](automated/repository-audit.json) · [图片对应表](automated/art-duplicates.csv) |

首轮及复测均记录到一条 Starlette 测试客户端弃用提示。首次运行包括全部受影响的 pytest 模块，复测集中在失败的校验和评阅入口示例。两个源码副本均省去历史证据目录。评阅中的 11 月真实 C1–C3 仍按其来源和日期阅读。本轮真实模型调用为 0，真人集中核验待反馈。

评阅者可以从索引运行一条快照隔离检查，再对照本页运行命令及结果。 [一项可复现检查](../../../../docs/TEACHER-REVIEW.md#快速复现)
