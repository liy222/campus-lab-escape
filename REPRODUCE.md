# 《逃离校园实验室》离线复现

评阅入口适用于完整 Git 检出和便携源码包。请在解压后的项目根目录运行。首轮建议验证“同一关卡的两个挑战，在难度更新后仍保留各自开局版本和成绩”，再试“错误存档没有覆盖当前进度”。两项都不需要注册真实账号、联网调用模型或提交密钥。

## 从零到一次可核对的检查

实测环境为 Windows、Python 3.14.7。已有匹配依赖可跳过安装。新建环境时在 PowerShell 执行以下命令，安装依赖这一步需要软件源或本地包缓存。之后的 Python 检查可离线完成。

```powershell
python -m venv .venv-review
$py = ".\.venv-review\Scripts\python.exe"
& $py -m pip install -r backend/requirements.lock.txt
```

也可以指定现有解释器，如 `$py = "python"`。在同一窗口中执行以下命令。每次选择一个尚不存在的结果目录。

```powershell
$run = "output/offline-review/round-01"
& $py -B tests/v5/run_current_evidence.py --execute --output $run
if ($LASTEXITCODE -ne 0) { throw "请先检查该目录下的 pytest.txt" }
Get-Content -Encoding utf8 "$run/assessment.json"
```

- 第一步运行真实规则、API 与临时 SQLite。执行目录从受检源码和静态素材复制到系统临时区，不复制玩家数据库。用合成夹具替代外部服务。只预览时去掉 `--execute`。需要覆盖 `tests/api` 与 `tests/v5` 整个 Python 范围时换一个目录并增加 `--full`。定向检查上限 300 秒，扩大范围上限 900 秒。超时不重试。
- 同一进程把运行时持有的登记摘要交给只读评价器，写出 `assessment.json`。第二步查看结果。看 `checks` 中每条判断、原因和 `log_lines`。退出码 0 为有限检查通过，1 为存在反例或进程失败，2 为证据不足。结果不会触发发布或付费。日志第一行是命令，末行是退出码。输出仅保留测试名和状态，故障定位可在本地用 `& $py -B -m pytest -q "测试文件::节点"` 单独复现，原始回溯请留在本地。
- `run.json` 绑定源码、命令和结果。新跑的时间、路径外的随机标识摘要、耗时可不同。复核已有目录时使用 `python -B -m evaluation.current 结果目录 --expected-sha256 已发布的登记摘要`。缺少摘要一律判证据不足。自己现算同一文件的摘要只能检查传输，不能证明来源。当前 Git 版的已发布摘要见[评阅入口](https://github.com/liy222/campus-lab-escape/blob/main/docs/TEACHER-REVIEW.md)。

## 观察与独立判断

| 看哪里 | 预期 | 发现差异时 |
|---|---|---|
| `difficulty-change.json` | 两个挑战同一个关卡，旧挑战与新挑战分别保留 1.0.0 和 1.1.0，受控时间 45 秒和 50 秒 | 版本混用、定义变化或时间变化均报告反例 |
| `C3-bad-checksum.json`、`C3-moments.json` | 坏档返回 409，当前状态摘要相同。三份正常存档分别恢复 | 不能只看状态码，逐项对比摘要 |
| `batch-calibration.json`、`batch-repeats.json` | 同房有基准、跨房不借用，两个关卡分别排除 3 和 1 条跨批重复 | 沿样本分母和分关去重记录核查 |
| `sharing-results.json` | 计时重放仅一条成绩，慢成绩不替换，恢复副本可读两种旧存档 | 不在玩家库操作，副本目标已存在须拒绝 |
| `calibration-cases.json` | 支持、反例、自述、误导、错误引用、批准及未批准的不适用共 7 条 | 未批准的不适用必须保留证据不足 |

把独立观察填入[结对复现记录](docs/review/peer-record.md)。未执行的项留空。要收集真人样本可直接双击[试玩记录表](docs/review/playtest.html)，导出匿名 JSON 后，用 `& $py -B scripts/import_human_playtest.py --input "导出的文件.json" --output "output/playtest-local/summary-01.json"` 生成本地分析。默认不写数据库，文件名和编号不含姓名、账号或密钥。模拟结果不能填作真人体验。

## 可选工程实验与桌面体验

```powershell
& $py -B -m contracts.v2.check_contracts --output output/offline-review/contracts-01.json
& $py -B -m experiments.v5.compare_circuit_witness
& $py -B -m experiments.v5.compare_sharing_rank_storage
```

两个实验各自在同一批输入下比较两种方法，先看解或响应是否一致，再看中位耗时。绝对毫秒值受机器负荷影响。恢复演练由上述临时库检查覆盖，日常运行无需还原数据库。

桌面额外需要 Node.js 和 npm，本次使用 Node 24。便携包不带已安装依赖。第一次使用在新解压目录执行 `npm.cmd --prefix frontend ci`，已有可用环境不要重复安装。

```powershell
npm.cmd --prefix frontend test
$env:VITE_GAMEPLAY_VERSION = "v5"
npm.cmd --prefix frontend run build
& $py -B -m scripts.run_v5 --open-browser
```

在本机 [127.0.0.1:8001](http://127.0.0.1:8001/) 使用独立的演示账号进入经典关卡。只需查看美术时直接打开[本地图集](美术图集.html)。真实生成和在线伙伴会消耗使用者的模型额度，复现无需点击。用 Ctrl+C 结束自己启动的进程。需检查共享、生成与密钥输入控件时可在已构建目录下使用以下模拟流程，需要本机安装 Chrome，端口 8002 空闲。按顺序执行，每项独立生成目录。

```powershell
$env:CAMPUS_PYTHON = (Get-Command $py).Source
$env:V5_BROWSER_OUTPUT = Join-Path (Get-Location) "output/offline-review/browser"
node tests/v5/run_sharing_browser.mjs
node tests/v5/run_key_safety_browser.mjs
```

## 从 Git 获取精简副本

在完整仓库运行 `python -B -m scripts.package_review --revision HEAD --output output/offline-review/source.zip`。核对输出的提交与 ZIP 摘要。`git_blobs_verified` 应等于 `files`。导出进程临时关闭换行转换，并逐个对照 Git 原始文件，发现差异时不写出 ZIP。全仓下可用 `python -B -m pytest -q tests/test_review_package.py` 在合成 Git 库验证换行处理、拒绝覆盖和不一致拦截。包仅含运行、复现、材料入口所需文件，不包含历史评分原件、账号库、环境或模型凭据。核查历史时请在[仓库](https://github.com/liy222/campus-lab-escape)选择相同提交。
