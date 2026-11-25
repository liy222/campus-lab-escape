# 结对复现：同轮读档保留挑战计时

复现一项 `RANK-03`。验证内容为同一轮挑战读档后，计时起点和已经累计的提示次数保持，完成时以原起点计时，读取已结束轮次的旧档会进入练习，原成绩保留。

## 运行入口

获取 GitHub `main` 上包含本说明的提交，记录完整提交号。Python 与依赖见[仓库准备说明](../README.md)。用仓库附带的合成关卡和 pytest 临时数据库，真实账号、存档、密钥和模型调用均无需参与。

```powershell
git rev-parse HEAD
python --version
python -m pytest -q "tests/v5/test_sharing.py::test_same_round_restore_keeps_clock_assists_and_cross_round_becomes_practice[archive]" --junitxml="$env:TEMP/campus-peer-rank03.xml"
$LASTEXITCODE
```

预期退出码为 0、一个用例通过。断言详见[同轮读档测试](../tests/v5/test_sharing.py)。项目侧此次执行的[原始输出](../evidence/project/stages/course-review-improvements-20261125/automated/targeted-tests.txt)及[结果说明](../evidence/project/stages/course-review-improvements-20261125/README.md)可供对照。

复现者请记录身份、完整提交号、实际命令、环境、退出码和原始输出或 XML。归档位置为[结对核验记录](../evidence/project/human-reviews/course-review-improvements-20261125/round-01/review.md)。目前状态为待同伴或教师实际复现。对方此前评分卡所述运行可作为线索，收到能关联版本、用例和原始结果的材料后再登记。
