# 共享升级失败后的 V5 恢复

适用范围为从共享前 V5 升级到共享版的[增量迁移](v5-sharing-leaderboard-plan.md#存储与事务)。升级前快照只含当时的存档。共享关卡、参榜记录和升级后新增的存档仍在升级后的数据库里，恢复期间应完整保留。

## 何时停止

自动备份生成失败、备份数据库校验失败、迁移标记缺失或迁移只建了部分表时，停止升级并保留启动日志。升级后发现旧档不能读取、同一次通关被重复记分或榜单无法解释时，由项目负责人确认影响，停止相关服务再检查恢复方案。涉及切换玩家数据时，由数据所有者确认备份时间和可能回退的进度。

## 恢复到隔离副本

1. 停止自己启动的 V5 服务，记下当前运行的提交、升级时刻和实际数据库路径。保留升级后的库、SQLite 辅助文件和日志。
2. 从原数据库同级 `backups/` 找到该次升级产生的 `game-v5-sharing-v1-*.sqlite`。以启动时点和对应原数据库识别备份，遇到不明来源先核实。
3. 在仓库根目录用以下命令创建新的恢复副本。路径示例需换成实际备份路径。脚本核对 SQLite 完整性、外键、V5 版本与共享迁移标记，拒绝已有目的文件。

   ```powershell
   New-Item -ItemType Directory 'recovery'
   python -m scripts.restore_v5_sharing_backup 'data/backups/实际备份文件.sqlite' 'recovery/game-v5.sqlite'
   ```

4. 在独立工作目录准备共享前的 V5 源码，例如本项目的 `8bd46aa218dbb89506eeacb81e1f1ea311ca6509`。先确认 8001 端口空闲。该版本只接受 `127.0.0.1:8001`，不能任选端口。若端口被占用，先停止自己开设的测试实例，其他服务保持不动。在该工作目录另开窗口运行后端，明确指定恢复副本的绝对路径。使用对应版本已构建前端；需要时按该版本 README 准备。

   ```powershell
   $env:GAMEPLAY_VERSION = 'v5'
   $env:AI_PROVIDER = 'mock'
   $env:SQLITE_PATH = 'D:\恢复目录\game-v5.sqlite'
   python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001
   ```

5. 确认能登录旧账号，读取一份原私人生成关卡存档和一份经典存档。核对房间、背包和一个已操作物件。共享前备份没有榜单；如需调查升级后的成绩，应从保留的升级后副本另行核对。准备重新上线时，先在恢复副本演练新版本迁移并重新读取旧档，再由负责人决定正式切换。

## 演练证据

课程复现只需要 [REPRODUCE](../REPRODUCE.md) 中的临时数据库流程。具名节点 `test_existing_v5_backup_and_migration_are_idempotent_preserve_old_json` 中的 `migration-recovery-copy` 同时检查拒绝覆盖、恢复前后数据、升级后两种旧档读取以及空大厅。真实玩家库恢复与切换仍须本人决定。

[共享迁移恢复测试](../tests/v5/test_sharing.py)在临时数据库验证自动备份、复制、拒绝覆盖和旧存档保留。重新升级恢复副本后，通过接口分别读取旧生成关卡存档和经典存档，并核对共享大厅为空。

[2026-11-26 具名恢复演练](../evidence/project/stages/course-review-recovery-20261126/README.md)提供执行命令、源码摘要、节点结果和恢复观测。[2026-11-25 定向检查](../evidence/project/stages/course-review-improvements-20261125/README.md)保留当时的执行范围。正式玩家库切换以真实操作记录为准。

[12 月 16 日具名节点（日志第 717 行）及退出码](../evidence/project/stages/v5-comprehensive-review-20261216/automated/portable/pytest.txt#L717)与[恢复前后观察](../evidence/project/stages/v5-comprehensive-review-20261216/automated/portable/sharing-results.json)对应同一轮临时库执行。在 JSON 中查找 `migration-recovery-copy` 可定位 7 项结果。
