# 仓库架构与现行 / 历史模块边界导航

本文档明确区分**现行 V5 生产主线**、**受保护的经典兼容层**与**过程归档/评价材料**，便于评审、维护与后续仓库瘦身定位有效代码。

---

## 一、现行 V5 生产主线（Active Mainline）

| 模块层 | 现行 V5 路径 | 职责说明 |
|---|---|---|
| **Web API 与安全边界** | `backend/app/api/v5.py`、`backend/app/main.py` | 账号认证、CSRF、`Host`/`Origin`/`CAMPUS_TRUST_PROXY` 校验、脱敏 500 异常日志、生成任务、共享与校准只读查询 |
| **生成与规则领域内核** | `backend/app/domain/generated.py`、`blueprints.py`、`structure_variants.py`、`generation_content_v2.py`、`puzzle_purpose.py` | V5 关卡编译与可玩性不变量准入审计（`audit_playability_invariants`）、多路径探索测试器（`explore_playability_paths`，仅测机械不变量）、BFS 证明、未发现线索词汇及动作门控、叙事守卫 |
| **难度校准引擎** | `backend/app/domain/difficulty_calibration.py` | 结构复杂度档案、确定性规则一致性校验、`v2.0.0` 双入口统一无偏分群统计、`<15%` 异常过难分流与 Wilson 95% 置信区间 / 基准门控 |
| **持久化与并发隔离** | `backend/app/storage/v5.py`、`sharing.py`、`calibration.py`、`saves.py`、`sqlite.py` | 主表操作、存档快照、共享挑战与提交后按 `share_id` 指纹乐观追加校准表（`level_calibrations`）、以及只追加导入审计/去重副表（`playtest_import_batches`、`playtest_import_players`） |
| **AI 编排与预算** | `backend/app/ai/v5.py`、`provider.py`、`budget.py` | 通用 `OpenAICompatibleProvider` 基类（支持 `CAMPUS_AI_BASE_URL` / `CAMPUS_AI_MODEL` 与独立模型计价 `CAMPUS_AI_MODEL_*_UNITS`）、严格 `DeepSeekProvider` 子类与 `pricing_source` 标记 |
| **前端 V5 主线** | `frontend/src/v5/`、`frontend/src/v5/visual/` | 工作台、共享大厅、挑战 HUD/排行榜、校准标签展示、未集齐资料密码/顺序谜题引导 |
| **契约与验收脚本** | `contracts/v2/`、`scripts/check_v5.py`、`scripts/run_v5.py`、`scripts/run_difficulty_holdout_eval.py`、`scripts/import_human_playtest.py` | 严格 Schema 契约生成与零漂移校验、一键全量门禁、真人盲测严格契约导入（强制 `--batch-id`/`source_sha256`/跨批次去重/`definition_hash` 强校验与 `--verified-manifest` 核验分级） |
| **V5 核心测试** | `tests/v5/`（含 `tests/v5/fixtures/`） | 全部 V5 契约、并发、校准、可玩性不变量、安全与配置测试（已清除历史 `evidence/` 常量） |

---

## 二、受保护的历史经典兼容层（Classic Legacy Compatibility）

以下模块服务于早期 3.4 经典三房间版本及对应回归门禁（`tests/api/` 156 项全量验收），为保持向后兼容与演示模式而独立保留，不承担 V5 新生成业务：

- 后端经典领域：`backend/app/domain/{rules,models,graybox_*,mini_*,puzzle_*,upgrade_*}.py`
- 后端经典路由与 AI：`backend/app/api/routes.py`、`backend/app/ai/{runtime,context,hints,mock,types}.py`、`backend/app/storage/ai.py`
- 前端经典页面：`frontend/src/{App,Assistant,api,game,style.css}` 与 `frontend/src/components/`
- 经典契约与回归：`contracts/{api.schema.json,routes.json,check_contracts.py}`、`tests/api/`

---

## 三、过程归档与评审证据目录（Historical Archives）

以下目录为课程工程过程证据与阶段评价产物，运行时代码不得依赖其中内容：

- `evidence/`：历史开发阶段验证快照与过程证据（单元测试 `test_planner_fixed.py` 已解耦迁至 `tests/v5/fixtures/`）。
- `evaluation/`：独立静态/冻结源哈希评价框架（`trusted/`、`v5/`、`runs/`）。
- `output/`、`review/`、`release/`、`docs/history/`：阶段汇报、对抗回传包与历史决策归档（`output/art-concepts/` 中 99 张已追踪的大尺寸 PNG 已自 Git 清理，仅保留轻量 JSON/MD/SVG 清单与本地未追踪回传包）。
