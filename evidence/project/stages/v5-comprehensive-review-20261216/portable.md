# 评阅用源码包 · 逐文件核对与离线复现

## 为什么复测

最初用 Git 提交 [ee52699a](https://github.com/liy222/campus-lab-escape/commit/ee52699a11fb4bc78936234ec9defb808481a76d) 导出源码。Windows 默认配置使 578 个文件中的 264 个产生换行转换。原有检查器按声明规范化文本后比对通过，但结对评价器需要夹具与 Git 原件的字节完全相同。首次评阅在执行任何计分用例之前停止。对照试验仅在导出进程禁用换行转换，差异降至 0。[同一提交的对照及导出命令](automated/export-check.json)

现在[导出脚本](../../../../scripts/package_review.py)只对单次 Git 命令设置换行选项，写出前逐个对照 Git 对象并拒绝覆盖已存在的 ZIP。新旧包规范化后的差异限于导出器、扫描器及复现说明。玩家数据库、环境、Git 全局设置、产品代码、游戏规则和评分规则均未因导出修复改变。

## 版本和来源

- 代表当前输入的是 [portable/run.json](automated/portable/run.json)，受检树为 `23fbf64413f1e8f68dd53923a2182b24f4e55720`，来自提交前暂存的源码。实跑完成后添加登记、结果和说明，提交后的验证按 466 个受检输入逐项核对。该树号不要求从远端单独取得。
- [前一版运行](automated/current/run.json)适用 `ee52699a` 的输入，保留原路径和原始字节。[首次运行](automated/first-run/assessment.json)中两个失败也保留。不同运行不合并统计。
- 检查器为 `campus-offline-2`，比对固定输入、命令、具名测试状态、退出码和实际结果。源文件身份依赖所用 Git 版本，重新下载时应核对指定提交。登记摘要只能检测不一致。复现实跑需由评阅者自行决定是否执行。

## 本次结果

| 入口 | 实际观察 | 适用范围 |
|---|---|---|
| `python -B -m pytest -p no:cacheprovider -vv --no-header --color=no --tb=short -o console_output_style=classic tests/test_review_package.py` | [两例通过，退出 0](automated/package-tests.txt) | 合成 Git 库保留 LF 和 CRLF。内容异常或目标已存在时拒绝写出 |
| `python -B -m scripts.package_review --revision HEAD --output output/offline-review/source.zip` | [候选包逐文件匹配 578/578](automated/export-check.json)，退出 0 | 实验时将 HEAD 替换为上方树号。提交后重新导出，ZIP 时间、注释和摘要可能不同，比较包内文件摘要即可 |
| `python -B tests/v5/run_current_evidence.py --execute --full --output <新的目录>` | [具名日志](automated/portable/pytest.txt)共 810 项通过、496 个子测试通过、1 条警告，耗时 546.26 秒，退出 0 | Windows、Python 3.14.7、临时库、模拟模型，项目实付 0。仍有 Starlette 测试依赖弃用提示 |
| `python -B -m evaluation.current <结果目录> --expected-sha256 <独立摘要>` | [8 项有限判断](automated/portable/assessment.json)通过。[复核与受控反例](automated/portable-replay.json) | 无外部批准、无真人或对抗组签署，不推断正式成绩 |

### 核查顺序

1. [DQ-02 共享开局版本](automated/portable/difficulty-change.json)与[日志第 265 行](automated/portable/pytest.txt#L265)。两个用户分别在校准更新前后加入，服务端受控计时为 45 秒和 50 秒。
2. [V5-C3 坏档](automated/portable/C3-bad-checksum.json)与[日志第 424 行](automated/portable/pytest.txt#L424)。错误校验和返回 409，恢复前后的受保护状态摘要相同。
3. [COMPAT-01 旧档恢复](automated/portable/sharing-results.json)与[日志第 717 行](automated/portable/pytest.txt#L717)。`migration-recovery-copy` 核查新目的地、拒绝覆盖、会话与两类旧档、再升级和空大厅。
4. [所有主张与任务对照](../../../../docs/v5-review-identifiers.md)给出其余测试与原始输出。前端与实验没有改动，按[各自的执行记录](README.md)读取，浏览器截图仍为自动化模拟。

在完整 Git 检出根目录执行下列命令。只使用复现包时，按[复现说明](../../../../REPRODUCE.md)采集新的一轮。

```powershell
python -B -m evaluation.current evidence/project/stages/v5-comprehensive-review-20261216/automated/portable --expected-sha256 4a9f86b4fdda9512430900c8b4e9fc8895fec1264c0bbaa7c97bc2def58627bd
```
