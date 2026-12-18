# 免密钥试玩、谜题操作与共享挑战

在 [4f7436f](https://github.com/liy222/campus-lab-escape/commit/4f7436f454910f7ea08c6b98d7f8ae1dcde4b511) 上修改后，使用 Windows、Python 3.14.7、Node 24 和 Edge 验证。[运行标识与范围](stage.json) · [如何重做](../../../../REPRODUCE.md) · [本人反馈已通关](../../human-reviews/v5-demo-experience-20261218/round-01/review.md)

## Windows 启动修复

在 [d29d4ce](https://github.com/liy222/campus-lab-escape/commit/d29d4ce0987203ecd4fc541139cb486ac20249c3) 的临时副本运行 `cmd.exe /d /c launcher.cmd`，原脚本退出 1，输出多条残缺命令。文件含 77 处 LF、0 处 CRLF。本机系统 Python 也未安装 FastAPI 与 Uvicorn。

修复后，脚本在 Git 中保存 Windows 换行，支持[本机解释器设置](../../../../release/V5.md#启动与停止)。用 `python -B -m pytest -q tests/v5/test_service_boundaries.py -k launcher` 检查换行、解释器选择和启动锁，4 项通过。原有启动及榜单文案回归 `test_appendix_launcher_portability_and_ui_difficulty_semantics` 通过。恢复“单关卡最快用时榜”表题后重新构建 V5 成功。命令均退出 0。

在带中文和空格的临时目录，用相同脚本、真实服务和新建数据库启动。将自动打开浏览器的回调换为读取页面，`/health`、首页和入口 JS 均返回 200，随后正常停止，退出 0。本次没有操作玩家库或检查系统默认浏览器能否弹出。下方 Edge 截图来自启动器修复前的界面运行。

执行 `python -B tests/v5/run_current_evidence.py --execute --output output/offline-review/launcher-20261218/focused`，退出 0。[18 项测试](automated/launcher/pytest.txt)和[8 项判断](automated/launcher/assessment.json)均通过，[当前核验命令](../../../../docs/TEACHER-REVIEW.md#核对当前提交)已指向新版本。旧记录保持原位。

## 对抗组难度校准回归

在 `dda0ead` 核对原始对抗材料，13 份输入与场景清单和仓库对应文件逐字节一致，清单文件 `MANIFEST.json` 的 JSON 内容一致。[30 项定向测试](automated/peer-difficulty.txt)全部通过，1 条警告，退出 0。范围及待验证项见[对抗组需求](../../../../docs/TEACHER-REVIEW.md#对抗组需求-fp-diff-01)。

复查教师索引时，原命令用 `launcher` 的登记摘要核对较早的 `focused` 目录，退出 2。修正索引中的目录后，使用同一摘要核对 `launcher`，469 个输入匹配，退出 0。两次运行的原件均保留。

## 看界面与操作

| 场景 | 观察和依据 |
|---|---|
| [登录后的首屏](screenshots/demo-start-1280.png) | 两种尺寸都能直接点击“试玩示例关卡”。通过真实界面拿钥匙、检查资料、操作机关、离开三个房间并重新打开结算。两次打开使用同一私人会话，未发送生成请求或模型密钥。[1280 日志](automated/edge.jsonl#L4-L47) · [1920 日志](automated/edge.jsonl#L107-L150) |
| [线路板](screenshots/demo-circuit-1280.png) · [设备顺序](screenshots/demo-sequence-1280.png) | 首轮自动通关后读图发现说明仍有内部资料编号，720 高度下按钮需要滚动。改成引用已发现的资料名，特写与机关左右排列。复查时检查了两份资料名、四个唯一设备标签和提交按钮边界。[对应观察](automated/edge.jsonl#L36-L39) |
| [共享排行榜](screenshots/leaderboard-1920.png) | 另用一房间模拟关卡验证作者与挑战者排名。通过接口准备谜题前置条件，界面执行最后出门、保存、读取、重开和重新进入。同轮读档保留计时起点，跨轮读档后显示继续练习。取消共享后仍能进入该练习。[操作记录](automated/edge.jsonl#L183-L207) |

全部截图来自自动化测试。共享榜中的用时属于合成账号，不作为真人难度数据。示例本身的跨账号发布、直接挑战和结算由[接口测试](../../../../tests/v5/test_demo_level.py)覆盖。固定示例与付费模型生成各自独立。

## 实际运行

下表按执行范围记录，退出码均为 0。不同批次有重合，不能累加为全套用例数。

| 操作 | 结果 |
|---|---|
| `python -B -m pytest -q tests/v5/test_demo_level.py` | 独立检查 5 项通过。两个并发首开请求得到同一关卡，隔离账号使用各自进度。重开数据库后保留存档。普通 AI 生成仍拒绝空密钥 |
| `python -B -m pytest -q tests/v5/test_generation.py tests/v5/test_sharing.py tests/v5/test_sharing_reopen.py` | 30 项通过，执行于笔记标题修订前 |
| `python -B -m pytest -p no:cacheprovider -q tests/v5/test_demo_level.py tests/v5/test_round2_ai_fixed.py tests/v5/test_material_auth_fixed.py tests/v5/test_generation_text_authority.py::test_original_discovery_gate_keeps_answers_out_of_Host_descriptions` | 标题修订后 21 项通过，包含发现条件、资料顺序和伙伴公开上下文。Python 检查有 Starlette/httpx 弃用提示 |
| `python -B -m contracts.v2.check_contracts --output output/offline-review/demo-20261218/contract-final.json` | [合同核对](automated/contract.json)包括 27 条路由、196 个可见状态和生成文件一致性 |
| `npm.cmd --prefix frontend test` 与 V5 模式的 `npm.cmd --prefix frontend run build` | 24 项通过，类型检查和构建成功。Phaser 分块有体积提示，浏览器验证在进入场景时加载 |
| [Edge 执行入口](../../../../tests/v5/run_sharing_browser.mjs) | 临时库、模拟服务、1280×720 和 1920×1080。[207 条观察记录](automated/edge.jsonl)均通过，包含请求和状态检查，非 207 个独立用例。外部请求为 0。执行后仅调整测试报告的来源字段与范围说明 |
| `python -B tests/v5/run_current_evidence.py --execute --output output/offline-review/demo-20261218/focused` | 独立源码副本上执行 [18 项具名测试](automated/focused/pytest.txt)，[8 项判断](automated/focused/assessment.json)通过。按[当时的摘要与版本](https://github.com/liy222/campus-lab-escape/blob/d29d4ce0987203ecd4fc541139cb486ac20249c3/docs/TEACHER-REVIEW.md)核对归档结果 |

本轮真实模型调用为 0。旧浏览器脚本只做了选择器适配和语法检查。没有据此认定历史全套、真实生成质量、首次玩家难度、同伴复现或正式发布通过。

## 初版示例的 Git 检出验证

按首页的轻量检出范围，在空临时目录用本地 Git 暂存树展开文件。以教师索引的摘要执行 `python -B -m evaluation.current`，退出 0。469 个输入匹配，8 项判断与已存结果一致。该副本中再次运行 `python -B -m pytest -q tests/v5/test_demo_level.py`，5 项通过，退出 0。此处检查的是 Git 文件是否齐全，没有测试 GitHub 下载速度。

对暂存树运行 `tools/check_document_roles.py` 和 `scripts/audit_repository.py`，均退出 0。现行文档未发现缺失链接。历史归档中仍有 [239 处旧引用](../v5-comprehensive-review-20261216/automated/archive-resolutions.json)及 3 个旧边界样本的解析提示，保留评分原件。
