# 当前架构与数据边界

桌面 V5 以 `scripts.run_v5` 启动。整个流程使用一台电脑、一个后端进程和本机 SQLite。浏览器提交意图，服务端确认权限、行动、进度、时间和成绩。[启动与复现](../REPRODUCE.md) · [接口合同](../contracts/v2/README.md) · [本轮检查](v5-comprehensive-review.md)

## 从入口到结果

| 路径 | 负责的事情 | 可核查的边界 |
|---|---|---|
| [界面入口](../frontend/src/main.tsx) → [工作区](../frontend/src/v5/Workspace.tsx) → [场景](../frontend/src/v5/GeneratedScene.tsx) | 首屏不加载 Phaser，进入经典或生成场景再加载。关卡 ID、主题和创建时间稳定选择美术 | 服务端状态版本决定能否接受回包。封面与游戏共享素材。引擎仍有首次加载成本 |
| [会话入口](../backend/app/main.py) → [V5 API](../backend/app/api/v5.py) | 校验主机、来源、身份、CSRF 和所有权。本机正式入口为 `127.0.0.1:8001` | 仅回环地址的直接连接允许 HTTP。配置非本地主机或代理时要求 HTTPS 与安全 Cookie。单靠转发头不能证明加密。未验证公网部署 |
| [任务与存储](../backend/app/storage/v5.py) → [生成线程](../backend/app/api/generation_worker.py) → [生成服务](../backend/app/ai/v5.py) | 事务先记录请求，再由有界线程处理。每个账号最多 1 个在途任务，同一服务全局 2 个。按请求号判断重放 | SQLite 保存状态，Key 仅用于本次内存调用。重启时中断记录按阶段标成失败或未知，不能重新发送。启动器阻止同库重复启动，手动多进程不在支持范围 |
| [蓝图](../backend/app/domain/blueprints.py) → [结构候选](../backend/app/domain/structure_variants.py) → [编译与准入](../backend/app/domain/generated.py) | 程序选择四种顺序结构之一、权限、答案和通行依赖，AI 提供主题内叙述、名称与谜面参数。校验操作、可见性、可解性并回放 | 生成结果按不可信输入处理，AI 无权写玩家状态。有限[动作词检查](../backend/app/domain/narrative_policy.py)不能排除所有语言歧义 |
| [共享](../backend/app/storage/sharing.py) → [存档](../backend/app/storage/saves.py) | 同一关卡共用固定定义。每个账号的私人试玩、共享进度与存档分开。有效成绩在行动通关事务中产生 | 计时不随本轮读档重置。跨轮读档转练习。按有效通关记录推导个人最佳，不维护第二份可变榜单 |
| [固定示例](../backend/app/domain/demo_level.py) → [关卡存储](../backend/app/storage/v5.py) | 登录后用空请求打开示例，服务端按固定蓝图和参数编译、回放。首次写入按示例版本和账号去重，再进入已有私人会话流程 | 不接受客户端关卡定义或密钥，不占生成队列，不自动发布。共享后每个玩家仍有自己的进度，示例通关不证明 AI 生成质量 |
| [校准领域规则](../backend/app/domain/difficulty_calibration.py) → [校准存储](../backend/app/storage/calibration.py) | 结构预测、遥测分群及版本快照分开。通关或重开后释放写锁再计算，按同一共享关卡的尝试指纹进行冲突检查 | 缓存按定义摘要和难度区分，锁保护且读写深复制，最多 256 项。外部批次可提供同房时间基准，站内实时统计缺此基准时不把普通、困难升级为高置信 |
| [提供方](../backend/app/ai/provider.py) → [预算](../backend/app/ai/budget.py) | 服务端选择模型与费率。客户端无法以请求更改模型地址或预算。当前支持配置兼容端点与 DeepSeek | 只向事先配置并信任的提供方提交所需内容。不要把账号、凭据、完整定义和原始异常发给模型或记录到评阅日志 |

## 兼容层和历史材料

- [基础存储](../backend/app/storage/core.py)提供 SQLite 连接、事务和共用表。V5 进程启动时不加载五代经典规则。[经典存储](../backend/app/storage/sqlite.py)和经典规则用于兼容，V5 经典会话及旧版独立入口仍需它们。账号数据库与旧版 `data/game-v3.4.sqlite` 分开。
- [旧版入口](V5-TAKEOVER-CHECK.md)用于访问经典库，不能恢复新版进度。共享迁移异常按[恢复手册](v5-sharing-recovery.md)先从备份生成隔离副本。
- `tests/api` 与 `tests/v5` 使用自带夹具。当前 Python 复现从临时源码副本运行，浏览器单独使用构建产物与模拟服务。旧视觉脚本只对应各自阶段，现行入口见[复现说明](../REPRODUCE.md)。
- [当前评价器](../evaluation/current.py)检查受控范围的运行结果。`evaluation/v5` 的历史登记、`evaluation/trusted` 及原始评价只解释对应版本。`evidence/`、`release/archives/`、`experiments/runs/` 原位保留，游戏运行无需这些档案。
