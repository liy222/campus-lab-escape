# V5 难度标签校准预注册协议与并发隔离规范

> **适用范围**：`campus-lab-escape` V5 生成关卡难度校准（`FP-DIFF-01`）及 `DQ-01` / `DQ-02` 核查口径。  
> **协议版本**：`calibration_version = 2.1.0` · `threshold_version = 1.0.0`（既有 `1.0.0`、`2.0.0` 历史记录保持只追加留存、按 `calibration_version` 区分新旧口径）
> **代码锚点**：`backend/app/domain/difficulty_calibration.py`、`backend/app/storage/calibration.py`、`scripts/run_difficulty_holdout_eval.py`

---

## 1. 难度语义定义

- **房间数（`room_count` ∈ {1, 2, 3}）**：表示探索规模。
- **难度（`easy` / `normal` / `hard`）**：表示**同一房间数规模内**的推理复杂度，不承诺“1 房困难必然比 3 房简单耗时更长”。
- **结构特征 vs 实测难度**：`puzzle_count`、`combination_puzzles`、`max_dependency_depth`、`cross_room_dependencies`、`minimal_required_actions`、`distinct_mechanisms`、`answer_guess_space_bits` 仅构成结构预测代理，不得直接冒充真人实测难度结论。

---

## 2. `DQ-01` 预注册统计口径（评估前冻结，禁止事后调参）

### 2.1 样本分群与排除规则

所有匿名行为统计必须严格拆分为以下互斥子群体：

| 子群体标识 | 是否允许进入无辅助首次通关校准 | 说明 |
|---|---|---|
| `first_time_non_author_unaided` | **是（唯一校准源）** | 首次游玩、非作者、未使用提示/探索伙伴、未查看外部攻略 |
| `assisted` | 否（单独汇总） | 使用免费提示或探索伙伴辅助 |
| `repeat` | 否（单独汇总） | 同一账号重复挑战或读档练习 |
| `author` | 否（单独汇总） | 关卡作者本人游玩记录 |
| `external_walkthrough` | 否（排除并单独计数） | 标记看过外部攻略的记录 |

- **硬约束**：玩家结算评级 `S/A/B/C` 衡量的是玩家单次表现，**严禁直接用于校准关卡难度**（`settlement_rating_ignored = true`）。
- **无偏与双入口统一分母口径（`v2.0.0`）**：无论是原始记录列表（`records`）还是预聚合群体（`cohorts`），作者、复刷与外部攻略记录均从分子和分母中彻底剔除；`sample_size`、`unaided_first_clear_rate`、`any_hint_rate`、`abandon_rate` 统一以**全部首次非作者尝试总数（`unaided + assisted`）**为分母（消除两条输入路径分母不一致及幸存者偏差），同时记录纯无辅助首次样本数 `unaided_sample_size`，且 `median_first_clear_seconds` / `p75_first_clear_seconds` 仅由无辅助通关记录计算。

### 2.2 必须报告的主指标（7 项主指标 + 1 项主观指标）

1. `unaided_first_clear_rate`（无辅助首次通关率）
2. `median_first_clear_seconds`（中位首次通关时间，秒）
3. `p75_first_clear_seconds`（P75 首次通关时间，秒）
4. `any_hint_rate`（任意提示使用率）
5. `median_mistakes`（错误提交次数中位数）
6. `abandon_rate`（异常退出 / 放弃率）
7. `post_full_hint_completion_rate`（完整提示后成功率）
8. `subjective_difficulty`（主观难度评分，未采集时显式标注 `null` / 未知）

### 2.3 冻结阈值与停止条件（`threshold_version = 1.0.0`）

- **最低有效样本量**：`MIN_SAMPLE_SIZE = 10`；高置信度门槛：`HIGH_CONFIDENCE_SAMPLE_SIZE = 20`。
- **同房间数三档阈值**：
  - `easy`：`unaided_first_clear_rate >= 0.70` 且 `any_hint_rate <= 0.30`；
  - `normal`：`0.45 <= unaided_first_clear_rate < 0.70` 且相对同房数 `easy` 中位用时倍率 `>= 1.25`；
  - `hard`：`0.15 <= unaided_first_clear_rate < 0.45` 且相对同房数 `normal` 中位用时倍率 `>= 1.25`。
- 严格执行下界约束：`unaided_first_clear_rate < 0.15`（在样本量达标时）不再进入健康 `hard`，而是单独标记为 `extreme_low_clear_rate_anomaly`（展示“异常过难（待复核）”），提示检查谜题或线索设计；达到 0.70 但提示率超出简单档上限时，保持未分档。
- **Wilson 95% 置信区间与高置信度门控**：达到最低样本量且满足分档时，仅当 `sample_size >= 20` **且**无辅助首次通关率 Wilson 95% 置信区间完全落入目标档位边界内 **且**存在同房间规模基准中位耗时完成相对倍率核验（`easy` 除外）时，才赋予 `high` 置信度；否则封顶为 `medium` 并输出原因说明。
- **公平困难与健康底线（全体适用）**：
  - `post_full_hint_completion_rate >= 0.85`；
  - `critical_ambiguities == 0`（故事承诺缺少对应工具、物件说明与必需规则冲突、提示指向不可见物件、完整提示后仍卡死均判为 `content_or_hint_defect`，拒绝标为健康困难）。
- **低置信度与偏差停止条件**：
  - 有效首次非作者尝试总数 `< 10`，或观测难度与请求难度偏差 `> 1` 档，或存在关键语义缺陷时，必须显式标记为 `uncalibrated` / `insufficient_human_samples` / `label_mismatch_exceeds_one_tier` / `content_or_hint_defect`，展示为“规则难度（待实测）”或“内容/提示缺陷（待修复）”，`calibrated_difficulty_eligible = false`，禁止进入以校准难度为前提的竞争榜单。
- **留出集验收门槛**：在未参与阈值设定的独立留出集上，预测难度与观测难度误差 `<= 1` 档的比例需 `>= 85%`（`HOLDOUT_TARGET_WITHIN_ONE_TIER_RATE = 0.85`）。

### 2.4 严格数据分级声明

所有报告必须将以下三层证据物理分栏、严禁混拼为同一条“真实通过”结论：
1. **自动结构矩阵（`real_blueprint_matrix`）**：对本仓库 `select_blueprint` + `compile_level` 编译出的 1–3 房 × 3 难度共 9 格真实结构实测可解性与最小操作数；仅证明结构边界与可解性，不等于真人难度。
2. **确定性校准算法边界校验（`deterministic_algorithm_cases`）**：18 条固定合成用例用于验证分档、顺序和超档偏差检测，不是统计意义上的独立留出集。报告声明 `statistical_validity = none_deterministic_algorithm_check_only`。
3. **真人小样本（`human_playtest`）**：当前阶段尚未开展独立盲测真人采集，状态明确记录为 `not_collected_pending_human_playtest`；上线前新关卡默认展示“规则难度（待实测）”。

---

### 2.5 结构预测和离线批次修订（2.1.0）

1. `action_density_v1` 根据每房最少行动量、组合谜题数、依赖深度、跨房依赖和机制数计算结构分。请求难度不进入公式，谜题总数仅用于解释。[实现](../backend/app/domain/difficulty_calibration.py)和[改变标签、谜题数的反例](../tests/v5/test_calibration_batch.py)均可核对。这些特征仍由同一生成规则产生，不能充当独立玩家难度验证。
2. 导入时只读一次原始字节，每一关按匿名玩家去重。批次写库时，先排除该关历史批次的重复尝试，再计算本次分关统计与同房基准。普通与困难需要相邻低档时间参照。时间基准至少需要 10 条合格的无辅助首次通关时间，且参考组能归入原请求档，未触发内容或时长异常。全部首次尝试的分母仍用于通关率。只有一人通关的 100 次尝试不能提供可靠的时间中位数。
3. 不跨房间数量借用基准，不用目标档自身做参照。`room_reference_audit` 记录合格时间数、实际档位及采纳情况。基准不足时，即使 Wilson 区间合格，普通和困难最多标为中置信。现有站内实时统计没有跨关批次基准，不能把离线结果外推到所有实时关卡。
4. [离线表](review/playtest.html)由记录者填写匿名结果。操作者须在结束后补录关卡 ID、房间数和预设档位，保存前核准编号。默认按未核验材料处理。人工核对来源和记录人后才可另附清单，清单与摘要相符仅说明对应同一批数据。没有本人或对抗组的真实参与记录时继续标记未采集。新生成的统计文件应使用新路径。

## 3. `DQ-02` 在线重校准与活动挑战并发隔离规范

### 3.1 零侵入副表架构

- 既有主表 `generated_levels`、`sessions`、`saves`、`shared_levels`、`shared_sessions`、`challenge_attempts` 的表结构与已冻结 `definition_hash`、答案、存档快照、计时字段均保持**零修改**。
- 新增两张独立只追加副表：
  - `level_calibrations`：每次校准只追加新版本记录（如 `1.0.0 -> 1.1.0`），绝不覆盖或删除历史校准记录；写入前强校验 `definition_hash` 与 `requested_difficulty` 未变化。
  - `challenge_attempt_calibrations`：每次共享挑战开启（`new_attempt`）时在同一事务内原子绑定当前生效的校准版本与样本时间窗（`INSERT OR IGNORE`，不可回写）。

### 3.2 生产实时写入

内容审核采用确定性规则与内容一致性校验（deterministic consistency/rule checks），覆盖预设故事动作、提示目标、物件描述与规则冲突，以及可用的提示后遥测。

当前实时校准覆盖共享挑战关。通关结算或重开令计时尝试终结时，先提交游戏事务并释放写锁，再从只读快照汇总已终结的 `finished` 和 `practice` 尝试。结构档案提取和校准计算在写事务外执行，只有核心指标变化时才以短事务重新核对快照并追加校准。按开赛时间及尝试 ID 排序，优先隔离作者、重复尝试和有辅助的首次尝试。首次无辅助非作者记录用于校准，练习记录计为放弃。现有尝试数据能观察站内提示和探索伙伴计数，外部攻略及完整提示后的完成情况没有采集字段。

仅当样本量、证据状态、观测难度、校准难度或置信度变化时，追加 `live-N` 版本。外部校准已有的有效样本量未被站内样本超越时，继续使用外部版本。重开后的新尝试在游戏事务内绑定当时生效的版本，本次提交后的校准供后续尝试使用。既有尝试继续使用各自的开赛快照。

### 3.3 并发时序保证（玩家 A 挑战中 → 后台升版 `1.1.0` → 玩家 B 加入 → 玩家 A 结算）

1. 玩家 A 加入共享关卡，其 `attempt_id` 原子锁定开赛时的校准快照（例如 `1.0.0` / `2026-11-01/2026-11-30`）。
2. 后台完成新一轮校准，向 `level_calibrations` 追加 `1.1.0`（`2026-12-01/2026-12-06`）；不修改 `generated_levels`、不修改玩家 A 的会话/存档、不改写玩家 A 的 `challenge_attempt_calibrations`。
3. 玩家 B 此时加入同一共享关卡，其新 `attempt_id` 原子锁定最新生效的 `1.1.0` 快照；关卡公开视图与新加入者清晰看到当前 `1.1.0` 版本与时间窗。
4. 玩家 A 完成动作并结算：A 的正式计时与历史成绩保留原样，且在 `challenge_projection` 与 `leaderboard` 中明确带有 `calibration_version = 1.0.0` 与原样本时间窗，与玩家 B 的 `1.1.0` 记录清晰分界、不发生无名混写。
