# Decisions

## 2026-12-16 · 课程交付前的三个决定

本轮从 `932ea69` 出发。用户确认评分材料原位保留、运行图使用高质量 WebP、准备匿名记录与结对入口。临近课程截止，项目优先级为旧档兼容、工程复现、可核验评价。玩法变更另行讨论。[候选条件、方法和停止规则](docs/v5-comprehensive-review.md)

### 结构与运行素材

继续使用现有 4 种顺序变体和四类谜题。允许多路并行的备选方案可能增加探索选择，但需要重验每条顺序的提示、通行与读档。本轮无需用新玩法证明已有承诺。早期原型未纳入产品或验收。186 张运行 PNG 改用保留尺寸和透明度的 WebP，图像文件从 326,326,120 字节降至 39,686,588 字节。颜色有损，首次进入场景还要加载引擎。[逐图记录](evidence/project/stages/v5-comprehensive-review-20261216/automated/web-art.json)

若出现画面质量问题，维护者可从 [932ea69 的原图](https://github.com/liy222/campus-lab-escape/tree/932ea6971ccef6877e740a700269ca1cdfc3e099/frontend/public)按清单映射重编码对应文件，复核尺寸、透明通道、主题特写与桌面解码。需要回退时应在独立副本中同时恢复原引用、清单、图集和对应 PNG，再构建检查。原始评分证据和数据库不参与。

### E1 · 固定线路选择

固定 3×3 线路解的候选顺序可预测。在相同输入上逐项枚举和校验预先选定的同一个解，得到相同旋转组合。11 对计时中位数分别为 112.6274 和 0.0197 毫秒。以相同合法结果、真实规则回放和更低中位耗时为采用条件。保留连通性校验，棋盘更改或结果不一致时停用该优化，维护者对照 `932ea69` 恢复搜索，再复核可玩性与存档。[逐次实测](evidence/project/stages/v5-comprehensive-review-20261216/automated/e1-circuit.json)

### E1 · 保留排行榜的单一成绩来源

对照 [11 月方案](docs/v5-sharing-ranking-adr.md)复测两个规模。在 50 和 500 个账号、每人 20 笔成绩下，直接计算中位耗时分别为 5.3803 和 61.1185 毫秒，派生表分别为 0.7104 和 5.4040 毫秒。两者响应相同，派生表重建另需 5.2363 和 52.5453 毫秒。派生表读取更快，也要求每次完赛维护对应行、处理一致性与恢复。当前为单机，继续以有效完赛记录计算，只在实际负载表明读取瓶颈时再评估。实验没有测量真实磁盘写入和联网延迟。[原始计时与回滚检查](evidence/project/stages/v5-comprehensive-review-20261216/automated/e1-ranking.json)

若升级后发现旧档不可读、分数重复或结果无法解释，停止相关服务。由维护者按[恢复步骤](docs/v5-sharing-recovery.md)在新副本复核，先比对经典与生成存档，再验证重新升级与空大厅。切换玩家库仅由数据所有者决定。当前自动结果只覆盖临时副本。

## 较早决策


- 2026-11-25：按结对评价反馈补记[排行榜 ADR](docs/v5-sharing-ranking-adr.md)。保留完赛轮次为成绩来源，记录派生榜单的读取收益、额外写入与重建代价。共享升级恢复使用升级前 V5 备份和匹配版本，见[恢复步骤](docs/v5-sharing-recovery.md)。

- 2026-11-04：用户明确批准共享与排行榜计划及全部已选规则。本机账号大厅主动发布，固定已保存定义；内部共享会话独立、对外generated+share_id；排行榜取服务端连续完整挑战的个人最快，作者可参榜并标记，允许辅助且累计标注。同轮读档不回退时间/辅助，跨轮或已结束轮次读档转练习，旧已完成成绩保留。只对真实action通关原子记分，不采信前端用时或restore结算。新数据增量表/独立迁移标记，旧状态和快照不改；当前旧付费评价属于旧源码，本轮不改旧pin或新增付费。具体合同和验收见docs/v5-sharing-leaderboard-plan.md。
- 2026-10-01: User explicitly authorized implementation, private liy222/campus-lab-escape creation, normal commits/push, specified existing Conda interpreter. Empty directory confirmed. No existing成果 overwritten.
- Accept three-room fixed puzzle, React/TypeScript + FastAPI + SQLite, six tools, server truth, visible-only AI, one-time confirmation, single save slot. Contract v1 must be frozen before module implementation.
- COURSE01 OPEN: solo submission, free topic, genuine peer review alternatives, grading/deadlines and formal CH01 approval need teacher confirmation; no surrogate human evidence.
- Human accept/reject-AI decision and playtest OPEN; do not fabricate.
- Real provider credentials/model and paid budget OPEN. Mock first, no paid requests. Engineering CH01 rehearsal may proceed after baseline; never claim teacher approval.

- M0 contract1.0.0 frozen by main after SPEC/schema review. Explicit knowledge-only inspect may add discovered clue/revision; AI progress always proposal. Control requests carry versions; reset preserves save, restore/reset new generation. Actual scaffold health/front200, build/pip check and 8 isolated mock checks accepted; no gameplay/real-AI claim.

- 2026-10-02: resumed from existing M0 and uncommitted R1 candidate; no prior成果 replaced. gh verified liy222; private repository created with specified description; existing M0 pushed and remote SHA verified. Default Windows sandbox broken; elevated shell works. Per-command Git safe.directory used without global configuration changes. Real model/budget requested; no paid calls authorized or executed.

- 2026-10-02: user selected DeepSeek4.1 Flash for game API (development delegate models unchanged). Official docs checked https://api-docs.deepseek.com/ and https://api-docs.deepseek.com/updates/: model ID deepseek-flash, base URL https://api.deepseek.com. Root .env is ignored; user owns credential insertion. Delivery assigned safe .env loader with environment precedence. Total paid-call budget still pending; no paid calls yet.

- 2026-10-02: user explicitly approved total paid DeepSeek project spend <= CNY10 covering connectivity, game validation, E1 experiment and evaluator. All paid runners must share a persistent local budget ledger, reserve conservative per-request maximum before calling, record returned usage, and stop before exhaustion. Approved model deepseek-flash. User must place credential locally; never print it.

- 2026-10-02 M1 acceptance: backend/frontend R1 stable; independent QA confirms API boundary and browser route at1280/768/390. R2 missing-fuse test is deferred toT13 (not deleted); first harness startup/reload assumption failures retained. SPEC allows homepage continue button after refresh; no requirement of automatic resume invented. No human playtest/teacher approval inferred. Begin full manual baseline with level1.0.0 and key retained before CH01.

- R1commit8a7348a09561102e5cb7146ad575349a2086bb30 pushed/private remote matches. ElevatedGit lacks author config; continued prior commits' Codex<codex@local.invalid> identity with command-only configuration, no invented teammate and no globalGit setting changes.

- T04 real adapter: actual official DeepSeek tool request + result return completed in evidence/provider/adapter-20261002T063154317917Z/report.json (exit0); two previousstrict-parserfailures retained. Runtimeledger cumulative upperCNY0.00230824 at fourrealcalls, not independently verified provider billing. This does not certify gameplayAI. M3 integration must keep network calls outsideSQLite write transactions, reserve AI request IDs beforecall, track owninspect revisions, and revalidate latestgeneration/revision beforeproposal and confirm. Shared paidProvider ledger remains canonicaldata/ai-budget.sqlite for game/experiment/evaluator.

- M2 accepted based on actual independentAPI/browser/checker evidence (20261002T070100514544Z,20261002T070144835Z,20261002T070319.030443Z). Full manual baseline/key retained and rootdata preserved. No full futureAI A14 or human acceptance inferred.
- M3 integration boundary: AI Runtime gets only visible projection + safe history and three callbacks snapshot/read_tool/precheck_proposal. Backend reserves shared request IDs before network, owns server turn cursor, finish atomically checks cursor/current state/refs/dynamic rule, and constructs authoritative public state/proposal/turn ID. Duplicate pending returns MODEL_UNAVAILABLE without new call; unknown/crashed reservation retained, never blindly paid again. Provider work outsideSQLite transaction; owninspect may advancecursor, externalrevision/gen change stops withoutproposal. OldM2 DB migration andreceipt compatibility required. Proposal confirmation binds serverparameters, generation andTTL; anyprogress/restore/reset invalidatespending. Runtime publicanswer/summary max4000,3modelcalls/5reads/1proposal/20seconds single/45total/1000output/1formatrepair.

- 2026-10-02 user answered course clarification: “不用管这个”. Course eligibility/teacher approver/deadline checks are no longer pursued or blockers. Continue all engineering implementation, E1, evaluator, CH01 engineering rehearsal and delivery under existing user authorization; do not claim teacher approval/real peer review. No further course-confirmation questions.

- T21 identity policy: preserve every original runtime raw SHA256. Main may approve only verified strict UTF8 CRLF→LF normalization (BOM/EOF/all other bytes preserved) to bind tested candidate to Git blob/commit/tree; canonical equality never asserts raw equality. Earlier QA harness hashes that changed remain historical/unbound; no rewritten evidence or target-selected normalization.
- T22 design accepted for implementation after T21: experiment B uses reversible column/dictionary representation, with decode(B)==A and identical current facts; the game's current grouping interface is not claimed compressed. Evaluation treats target sources as untrusted data, imports/executes none, and uses its own trusted adapter with the original shared budget ledger only. Finite paid gates do not increase project CNY10 cap; uncertain charge/response remains unknown, never zero or automatically retried.

- M3 controlled real gate M3-real-GO-20261002T1200Z executed only after final mock checker0. One turn/two calls, firstforcedget_inventory thenmodel-generatedknownclueproposal andtestplayerconfirm passed; replays no charge. Additional upper0.00804624CNY, canonicalcumulative0.01035448 at6settled/0unknown calls. Not human acceptance/naturaltoolchoice/wholegameAI proof. T18 scopes and initial harness failures retained; Main proceeds T21 identity freeze and only then experiments/evaluator writes.

- T21 Main accepts baseline_v1 product commit7821af4efe0613c20a80ea164c1dab1c0f288bab, rawmanifestSHA9c36943cbb6e4fe08b6e176445ba91835fafa79a2077c2155bbf8d613f8b07c1. Bound60sources/14artifacts; ignored3buildresources runtime-only,6older QAfile records unbound. CRLF-to-LF verified only, no ignored product mismatch. Main helper JSONlist/generatedresource compatibility failures preserved. Subsequent experiments/evaluator code must not change game baseline before E1.

- T21 independentP2 T21-DOC-001=MainT21-META-001 identified stalepaid_scope in derivedfacts. Added acceptance-M3-v2 and identityaddendum0b181dda973d62cb3c212b4a85766fe576851f6afd98f19c8e5284e38c87ca53, retaining alloriginalrawartifacts/manifest. Independent correctionreviewexit0 closes issue; no productfix/testresults rewritten. Evaluator uses explicitly registeredfactsrevision2.

- 2026-10-03 T22 experiment scope accepted from fresh independent764checks/actualexit0/83 unchanged sources. Keep game baseline unchanged throughout E1. Main finite pilot gate E1-pilot-20261002T165125234989Z binds six inputs and freeze, max6 requests/0.70CNY extra cap; all worst reservations sum0.659256CNY. This is admission approval, not completed calls. Formal72 needs actual known-usage pilot review and a separate finite gate; no retries replacing failures. Original total10CNY ledger remains authoritative.
- T26-EVAL-001 all-scope unknown/reserved admission defect closed only within independent fake budget checks; no real overspend claimed. T26-EVAL-002 invalid model-suggestion audit reflection is a release blocker for evaluator, repaired by Owner then independent retest required. Invalid replies must not persist arbitrary fields; validated K4 original PASS suggestion and final deterministic FAIL remain auditable.
- Event evaluator extension is approved in principle after stable independent T26 acceptance: add separate Main-pinned event manifests/claims/windows/freezes for E1/E2/E3, preserving every original baseline/calibration input hash. Target self-claims cannot register evidence or waive MUST; each event focuses two or three claims. Genuine human signoff remains null until provided.

2026-10-05 E1: preserve all72 terminal rows and failures; independent T25 1829exit0 accepts stopped-run identity/metrics, not full formal completion. Only11 prefix pairs; B prompt reduction16.04% descriptive, unequal cache confounds cost, no advantage claim. Retain game context policy. Human identifies timeout fee CNY0.05; Main accounting helper retains full162920000units/NULL tokens and requires QA before apply. Original raw timeout/historical unknown unchanged. CH01 engineering rehearsal approved by Main after101-source exact raw archive, no teacher/human signoff invented.
2026-10-05: Preserve both pre-process external dispatch rejections and require concrete payload approval; never treat finiteMain gate as executed or bypass rejected calls. Independent49 continuation449 passes but remains uncalled. E2/E3source identity uses complete actual153/57 maps and162Main immutablearchive aliases; allow only fixed identityalias in same approved archive release, keepstrictRAW/Mainpin/reparse/allsource checks. Priorv1window260schemafail/v2unsupported retained. T326014 clean-source PASS uses existingConda and unique v2/v1 DBs, not newOS/env or human acceptance. Originalgamecontext retained while E1 incomplete.

2026-10-05: Apply explicit human external-payload approvals only to their two exact previews (49E1 and3calibration); no blanket approval for other claims. ActualE1 stops after unknown MODEL_UNAVAILABLE on order71, upper0.094536 retained. Allpaid stopped including approvedcalibration until accounting closure; lastorder72 notsent and failedcalls not retried. Main accepts new79checkCH01 structuralQA and6014fileT32read/hash certification at exactfc70 scope. No model superiority, human signoff or full72responses inferred.

2026-10-05 user explicitly directs no additional effort investigating fees and fewer tokens. Retain complete conservative charge for each failed paid request; do not assert supplier cost, recovered tokens or successful response, do not reduce charges/increase original CNY10 cap, do not retry failed requests. New calibration second call whole0.051528 charged, exact row state/reason only, helper actualexit0/fd360d keeps85calls/upper0.51150184. Generic bill queries cease. New six-payload gate preparation auto-review rejected BEFORE execution for missing specific transfer authorization; pure preview safer alternative0/8568d2, no gate/ledger changes. One combined payload question pending; unaffected work continues.


## 2026-10-06 prompt repair accepted offline
Main re-read independent QA:223 checks/36 scenarios/30 captured mock payloads,81 raw sources unchanged,actual exit0 b1dd96. Only explicit citation IDs/output-schema guidance added; strict checkers and old records remain. Evidence: evidence/integration/prompt-repair-accepted-20261006.json. New8 concrete payload authorization remains pending; old approved6 were already dispatched once. Latest verified remote before this acceptance: f80c6af075f6041aa11a4f79ba2e6cb1ea9ecd80. T31 documentation is being corrected to bind exact hashes; T32 fresh-directory real AI and genuine human acceptance remain unverified. No repeated full regression or fee investigation.


## 2026-10-06 human-requested pause
User exact: 尽快完成现有小任务后暂时停止. Current small tasks completed: T31 v5/51 Main raw hash pairs accepted; A28 read-only preparation/relay review finished SOURCE STOP without invocation. Main stops this owned mock demo only (taskkill0; supervised process intentionally ends1); saves and environments preserved. No new paid calls, symlink, credential injection or background automation. New8 evaluation authorization, A28 real segment and genuine human signoff remain pending; old6 calls never replay. Recovery entry: evidence/integration/pause-checkpoint-20261006.json and release/README.md. Resume only when the user requests it. All chronological older states remain history.


## 2026-10-06 human-requested resume
User: 继续，尽快完成. Pause revoked; Main resumes only remaining finite acceptance and delivery. A28 initial file symlink attempt exited1/c4f09f before provider dispatch (0calls); preserve record. New source-identical10778 directory and Root canonical ledger directoryjunction prepared0/c986b6; no data/budget copy or source guard relaxation. Independent fast review before paid segment. New8 revised evaluation approval still pending; old6 payloads not resent. No full regression or fees investigation repeated.


## 2026-10-06 final actual engineering acceptance
A28 new fixed-source directory controlled true-provider check actualexit0/6c6318,2calls/1turn,independent105/105 exit0/e56e64; original0-call symlink privilege failure retained and avoided via new directoryjunction using same original ledger. New approved8 evaluation calls actual3/2/3 eachprocess0 (b12baf/36d62b/e00085),source14 unchanged; calibration11/11 (3paid+8deterministic),E1registered stopped-materialPASS2,CH01scripted-engineeringPASS3. Independent75/75 actual0/02f6ff. No old outcome/call replay, no new budget/invoice claim. Full source/mock clean and controlled true segment are separate accepted scopes. E1frozen72 terminal still69complete/2fail/1notcalled and34completepairs/36planned; no fabricated full success. Human explanation/signoff remains unprovided; excluded course questions not pursued. Deliveryv6 is final document epoch, then normal commit/push.


## Final delivery handoff, 2026-10-06
Deliveryv6 stable SOURCE STOP; Main81 current path/SHA pairs passed with no mismatch, source14 unchanged and7document hashes match Owner report. Existing failed/unknown/notcalled/olderINSUF records preserved. Local free mock demo started at http://127.0.0.1:5173/ with explicit v2 database; no background Agent/paid work. Engineering/source/scoped actual acceptance completed; genuine human gameplay explanation/signature is still unprovided and the experiment retains its statedpartial terminal outcomes. No pending new8 authorization or uncalled new8 jobs remains. Normal final commit/push follows; exact synced SHA is current Git HEAD after verification.


## 2026-10-06 one-click startup addon
User requested Windows double-click startup. Added 启动游戏.cmd with specified Python, v2 database and free mock provider; scripts.dev opens the browser only after both services are healthy. Actual launcher from scripts directory passed frontend/backend HTTP 200; Ctrl+C stopped both services with no remaining listeners. Interrupted Windows CMD wrapper exited1, preserved without claiming exit0. Evidence: evidence/integration/one-click-startup-20261006.json. Earlier product tags/source and document hashes remain historical; this is a separate addon epoch. No dependency install, environment reset or paid call.


## 2026-10-06 gameplay AI settings task
User requested an in-game mock/real AI selector and manually entered API Key. Main dispatched play_ai_backend and play_ai_frontend with requested gpt-6.1-sol/high, as returned by spawn task creation; Main runtime is not independently verified. Backend owns routes.py and ai/runtime.py for this epoch; Frontend owns Assistant.tsx/api.ts/style.css. Credentials are ephemeral request headers to the local backend, never persisted or sent as model content. Explicit mock is free; explicit deepseek requires entered key and fixed existing official provider/model, retains canonical budget. Independent QA follows stable SOURCE STOP; no paid call is needed to implement or verify this task.


## 2026-10-06 gameplay AI settings accepted
Stable five-file implementation accepted after independent API7+9 and actual Chrome375/1280 exit0. Existing backend regression46+88 passed; frontend build0. Key is password input in React memory, only passed to local AI-turn request headers; request-specific provider and original canonical budget retained. Refresh/mode/session/reset/restore clears key, no save/database/model-message credential leakage; mock proposals and manual actions verified. Main reread report, checked candidate hashes and viewed mobile screenshot. Initial browser-script assumption failure retained. No paid calls or real-key validity claims. Evidence: evidence/integration/play-ai-settings-accepted-20261006.json. Normal private GitHub synchronization follows.


## Upgrade epoch 2026-10-06
Primary accepted upgrade design baseline: docs/upgrade-plan.md, copied byte-identically from the user attachment. The old execution-plan remains historical scope/evidence. Execute v3.0 -> v3.1 -> v3.2 -> v3.3 -> v3.4 -> v4.0 -> v4.1 -> v4.2; no Phaser/final art before full v3.4 graybox passes. Reuse current backend/API/AI/storage/sync; retain three rooms and stated small puzzle scope. Baseline HEAD502a383 first full reads and existing pytest/build, then v3.0. Each version requires actual main route/save/restore/reload tests, old-save policy, documents and own normal commit/push using liy222 identity. Keep reports concise, simple tasks Luna, implementation/complex independent review Sol as needed; no Astra unless necessary. Prior ignored runtime artifacts remain untouched. Actual dispatch configurations are recorded in evidence/upgrade/baseline-plan-20261006.json; Main runtime not independently verified.


### Upgrade baseline accepted / v3.0 active
Actual baseline pytest80+212subtests and frontendbuild exit0; team full reads completed after re-reading truncated output. Evidence: evidence/upgrade/baseline-accepted-20261006.json. v3.0 limited to information/interactions/neutral feedback, same level2/save schema. Backend owns rules.py; frontend Luna owns App.tsx/style.css; QA Luna prepares independent new tests and full browser main route/save/restore/reload after stable candidate. Every stage commit/push remains required. v3.1+ will inject rule/state models into original Store, with legacy entry and separate production upgrade database; no new stack or silent old-save reinterpretation.


### v3.0 accepted, synchronization closing
Independent actual82pytest/220subtests/build0; ChromeR1-R2-R3-EXIT,8wrongtarget attempts preserve state/revision/inventory, R2 save/restore/refreshcontinue and desktop1280/mobile375 layouts passed0. Main checked source RAW against stable candidate and browser before/after. Earlier QA helper/selector failures preserved. Backend level2.0/schema1.0 unchanged; old saves remain compatible, no data migration. Evidence: evidence/upgrade/v3.0/accepted.json. No Phaser/final art/paid calls or human playtime claims. Independent v3.0 commit/push before v3.1GO.


### v3.1 multistate implementation GO
v3.0 commit1499610 and tagv3.0-gameplay-information verified on private remote, authorliy222. Backend Owner now owns newupgrade state/rules, Store and AIStore shared rule dispatch, main and contract generator/schema/routes for this epoch; Frontend Luna owns current3UI/API plus optional vite-env declaration; Delivery Luna owns dev launcher/CMD and README/UPGRADES. Legacy create_app remains original rules, production upgraded; use separate game-v3.1 DB/storage namespace and same-code legacy opt-in to preserve oldsave access. Newmanualinteract strict, four serverdevice state chains, old clue network until3.2. Formal independent QA waits stable source. No minigames/hints/art/Phaser yet. Plan: evidence/upgrade/v3.1/plan.json. Main runtime and resumed agent runtime not independently introspected.

### v3.1 save integrity and evidence epochs
Retain explicit legacy and injected upgrade rules in same Store/API/AI transaction stack. Separate upgrade DB/session prevents silent snapshot reinterpretation; malformed/crosslevel snapshot rejects without overwriting live session or save slot. Independent QA found missing final-panel observation invariant; fixed then fullAPI89/235 rerun0. Earlier build/browser source epoch preserved honestly, not rewritten as final-source browser.

### v3.2 clue dependencies
Clock/sample combine for cabinet; LAB-42 and starttime become terminal credentials; earlysource symbols plus terminal index permutation and finalconsole legend combine for finalcheck. Fouritem roles slide/fuse/paper/card, manual doors allow exploring facts before corresponding use. NewlevelDB/session preserves priorlevels; no automatic state reinterpretation. Actual rotating circuit/sequence input introducedonly3.3.


### v3.2 accepted, 2026-10-07
Three-room/four-item clue redesign accepted: fixed fullAPI97/257 exit0, all23source/tests before-after identical. First runtime existing-clue text forgery failure retained; narrow complete-record/duplicateID guard independently closed. Originalcandidate build0/Chrome61checks0 (main route/save/restore/reload/OS restart/mobile/oldentries) retained honestly; no UI delta so not rerun afterguard. Evidence evidence/upgrade/v3.2/accepted.json. No paid/Phaser/human timing claim; own commit/push precedes3.3.


### v3.3 mini-games GO, 2026-10-07
v3.2 commit519c8d0/tagv3.2-puzzle-redesign verified on remote, author/committerliy222; stage60 privacy0 and source/docwhitespace0. Current Oct07 agents own exact plan paths in evidence/upgrade/v3.3/plan.json. Backend cross-AI limited to protecting minigames from reads; cross-Spec docs/contracts owned by Backend. FrontendLuna also owns launchers and mechanical docs. QA may change old3.2 fixture selectors to explicitv3.2 only, no weakened assertions. Only circuit+sequence now; noPhaser/hints/score until3.4.


### v3.3 accepted, 2026-10-07
Circuit graph/partial rotation persistence and device sequence accepted on frozen27sources. Independent fullAPI first105pass/291subtests plus1QAwrongexpectedpanelinteract; correct reject expectation directed1pass/3subtests0 provides jointcoverage, not a later full106exit0. Chrome102checks/build0 with save/restore/reload/OSrestart and oldnamespaces; Main viewed partial circuit/sequence screenshots. First QA launcherflag mistake retained then byte/config0. ActualrootCMD/humanplaytime/realmodelquality unverified; paid0/Phaser0. Evidence evidence/upgrade/v3.3/accepted.json; owncommit/push before3.4GO.


### v3.4 complete graybox GO, 2026-10-07
v3.3 commit58587cf/tagv3.3-mini-games pushed/remoteverified0, author+committerliy222; stage61 privacy0 and source/docwhitespace0. Ownership and exact constraints: evidence/upgrade/v3.4/plan.json. Backend may temporarily edit AIruntime/newhints helper and storageAI hint request/finalization alongside normalrules/Store/main/contracts/SPEC/leveldesign. Provider/auth/budget code remains frozen. FrontendLuna owns hint selector/settlement/launcher/doc updates, noPhaser. QA owns independent newtests/evidence, runs afterstable. Statistics restore with savedrun; server realelapsed includes offline time; no fabricated human timing. Nextvisual gate waits accepted/pushed3.4.

### User visual-stage hold, 2026-10-07
User explicitly requests stopping before the visual upgrade to supply a detailed plan. Complete only current v3.4 frozen-candidate independent QA, necessary fixes, documentation and normal commit/push. Do not begin v4.0, install Phaser, or perform visual implementation/research until a new user instruction. Existing v3.4 source ownership remains; no paid calls.

### v3.4 accepted / visual stage held, 2026-10-07
Main accepts frozen38-source v3.4 graybox from independent joint QA: first full118methods/315subtests+1newQA erroneous503-mapping expectation (exit1), corrected new method1+3subtests exit0, finalbuild0/Chrome132checks0/issues[]/launcherbyte0. No product fix or second full-green claim; repeated subtests not summed. Three hint levels, two optional stories, statistics/time/score, route/save/restore/reload/OSrestart tested. Evidence: evidence/upgrade/v3.4/accepted.json and qa/result.json. Root CMD not interactively launched; no paid-provider quality/human20-30minute claim. Final version tag v3.4-graybox-complete resolves accepted commit after authorized normal synchronization. Explicit user hold: stop before visuals; no Phaser/v4 work until user provides detailed plan.

### v3.4 remote sync sealed / stopped before visuals, 2026-10-07
Private remote main and tag v3.4-graybox-complete verified at 49a2f925a78055552781685e79ee96496bb9bdd6; GitHub author and committer liy222. Initial version staged64files, selected-secret/runtime-path audit0 and source/doc whitespace0. Main now owns only mechanical post-sync metadata in README.md/release/UPGRADES.md plus normal root progress/sync evidence; Delivery docs.json hashes remain the preceding historical document epoch. No product/source/spec/QA file changes, no retest or additional paid calls. Visual development is STOPPED pending user detailed plan; no Phaser introduced.

### User multi-time save feature GO, 2026-10-07
User requests freely choosing moments to save and load. Main authorizes additive manual archive/list/selected restore inside current authenticated session; preserve old single-slot endpoint/data, snapshot versions and all graybox/AI behavior. Exact routes/metadata/ownership/replay policy in evidence/integration/multiple-saves/plan.json. Backend owns newStore saves helper/minimal table hook/request models/routes and crossSpec contracts/docsSPEC; FrontendLuna owns App/API/style plus Delivery README/UPGRADES; QA owns newtests/report/evidence and formal runs afterstable. Existing Oct07 dispatch configurations are historical facts only, resumedruntime/Mainunverified. No newagents/Astra/paidcall, no delete/export/cloudaccount/autosave/Phaser/visualwork. Root owners Main handles integration and normal liy222 commit/push.

### Multiple-saves verification recovery, 2026-10-07
User resumed after prior QA quota error before formal evidence existed. Only Main remains in live agent inventory; no new agents created. Main integration temporarily owns formal execution output artifacts under evidence/integration/multiple-saves/qa and operates the previously independently authored/frozen QA scripts. Original QA source/review preparation remains untouched; Main records acceptance separately, with actual operator and limitations. No restored model/runtime identity is inferred. Frozen41-source candidate still matches, no product edit. No paid calls/Phaser; scope and visual hold remain. Evidence: evidence/integration/multiple-saves/recovery.json.

### Multiple-saves QA resumed / final document handoff, 2026-10-07
The prior root-only inventory was a point-in-time recovery snapshot. Existing upgrade_qa_oct07 subsequently resumed and owns actual formal tests/build/Chrome artifacts and final independent QA report; Main has run no duplicate formal suite. No new agents or runtime-model inference. Main now owns only mechanical final README.md/release/UPGRADES.md metadata plus normal root integration/acceptance/Git. Previous Delivery documentation hashes remain historical. Product41 candidate stays frozen; visual hold and paid0 remain.

### Multiple-saves accepted, 2026-10-07
Main accepts frozen41 sources from existing independent QA: first full API exit1/126methods+336subtests with two new QA protocol expectation failures; narrow correction directed2methods/9subtests exit0, no product change or second full green claim. Build0/Chrome149checks0/issues[]; route/three moments/selected restore/cancel/reset/reload/processrestart/legacy/auth/integrity/replay covered. Current tab/session scope; no cloud/export/delete/autosave. Existing warning and no human timing/rootCMD interactive claim remain. Actual operator QA resumed, no duplicate Main suite/newagents/Astra/paidcalls. Main mechanical final docs own README/UPGRADES, historical Owner hashes preserved. Evidence: evidence/integration/multiple-saves/accepted.json; normal liy222 commit/push next; visuals held.

### v4 visual upgrade authorized, 2026-10-07
User supplied final visual plan and requests implementation. Main integration copies accepted input byte-identically to docs/visual-plan.md. This now governs fixed-view2D visual stage over prior2.5D direction; visual hold is revoked for sequentialv4.0(R1)->v4.1(R2)->v4.2(R3/polish), each actual tests/build/route/save/reload/docs/commit/push gate. BaselineHEAD9762fae preserves later multi-time saves and existing rule/API/AI/schema1.4/level3.4. Backend/contracts frozen absent proven defect. New visual epoch may delegate under standing role rules; old multiple-saves no-new-agent restriction stays historical to that completed epoch. Main input-copy/integration/git/rootdocs; Frontend implementation, Luna originalSVG assets/Deliverydocs, existing independentQA baseline/preparation/formal. No paid calls/Astra/human acceptance invention. Baseline run before product edits; actual requested spawn configurations recorded only on successful creation, resumed/Mainruntime unverified.

### v4.0 rendering compatibility
Phaser4.2.1 is pinned. Original SVG assets use the Canvas renderer for fixed-view2D: the owner observed a black WebGL surface despite functional readiness, so Canvas was selected before formal QA. Percent-encoded Vite SVG data URIs are normalized at the loader; input.windowEvents=false prevents React closeup controls from activating background hotspots. These are presentation changes only; backend/contract40 paths remain frozen. Clock artwork hands were corrected to21:17 before candidate freeze. Initial failed owner evidence is retained.

### v4.1/v4.2 visual reuse and delivery decisions, 2026-10-08
R2 reuses the same Canvas bridge, server VisibleState, four-slot inventory, Notebook/Assistant/menu and archive controller; only public device/module IDs become scene inputs. R2 was independently accepted/pushed161d3e6; backend40/level3.4/schema1.4 remained unchanged. FinalR3 keeps sequenceDraft solely as player input and submits existing public affordance to the server; no frontend answer solver or new rule layer.
Final polish uses local quiet WebAudio synthesis rather than paid/external samples, with trusted user gesture, mute and reduced motion controls; sound/animation follow received current-generation events and snapshots stay static. Original SVG assets stay versioned; final correctness awaits frozen4.2QA. Lazy Room/Scene imports plus a separate Phaser chunk improve initial/legacy loading without claiming a smaller engine. FirstOwnerbuild reports main283.47KB andPhaser1388.18KB with existing >500KBwarning; final formal measurements will be recorded separately. No newenv/deployment/paidcall or gameplay rewrite.

### v4.2 final evidence, 2026-10-08
Final QA build stdout measures main294.66kB/gzip91.83kB and separatePhaser1388.18kB/gzip371.84kB; these replace earlier Owner figures for this final build, not historical evidence. Production first launch avoids Phaser until start. Three-room SVG fault/retry and native one-shot-vs-ambient/no-replay checks passed jointly. Module-import fault injection and human acoustic/game-time acceptance remain unclaimed. All progress and settlement still derive from existingserver rules; no newbackend authority.

### Stage UI integration decision, 2026-10-08
User clarified that the unwanted old-looking interface means the controls surrounding the graphic. Default visual and legacy game-grid were already mutually exclusive; simultaneous old/new scene rendering is not claimed. The correction gives the visual game one viewport stage and places desktop HUD, inventory, feedback and controls within the actual 16:9 Canvas frame. CRT login remains within the physical screen. Compact portrait/short landscape use readable, scrollable in-stage form overlays with reachable world objects; these are not external webpage sections. Assistant remains mounted in the same session, preserving ephemeral key memory. Backend, API, AI, archives, schema, artwork and legacy rules remain unchanged. Formal validation is focused on this presentation change rather than repeating the unchanged full API suite.

### Stage UI accepted evidence, 2026-10-08
Independent focusedQA kept seven browser failures and closed three presentation findings through exact delta freezes: native confirmation44px, actualinventorybutton44px with46pxportraitframe, andshortlandscape feedback/HUD separation. Four changed candidate builds passed; finalremainingend87 andfeedback63 each exit0/issues[] supplement unaffected earlier checks, not a singlefullgreen/newfullroute claim. Main actual8deb6e matched152sources/65newartifacts/153immutable/238oldv42artifacts and viewed7actualPNG. Headless emulated touch and publicmock prerequisites are disclosed; no newOSrestart/rootCMD/human timing/providerquality/paidcall claim. Normalidentity/tag synchronization follows acceptance.

### Closeup interaction and early panel display, 2026-10-08
Installed Phaser4.2.1 Structs.List.removeAll(true) uses true as skipCallback, not destroyChildren. Prior redraws removed old objects from the display list while retaining interactive zones. Each room now destroys a copied child list and checks intents against current-view hotspots, so hidden background regions cannot act while legitimate container/tray children and current device inputs remain usable.
The user requests the four panel graphics immediately after research-strip insertion. v3.4 opts into earlier public sequence metadata at observed STRIP_INSERTED; v3.3 keeps its old projection. Local draft editing may happen before card use; submit affordance and backend validation still require FINAL_CHECK. Artwork state continues to reflect actual door/panel state. No schema, persisted field, trusted answer, provider or budget change; same-version saved facts are reprojected without migration.

### Closeup / panel verification boundary, 2026-10-08
Focused QA verifies hidden background mouse/touch/keyboard isolation while valid cabinet/tray interactions continue, earlier public devices/draft with submit gated, save/reload/restore and existing final sequence/EXIT. One targetAPI8 and one build passed; firstR1 scopes and finalremaining68 are joint coverage, not a singlefullgreen browser run. Two newadapter failures preserved with unchanged product. NewEXIT screenshot is dark during existing transition; won/Victory DOM passed. No fullAPI repetition, physical-device/human timing/processrestart/launcher/paid-provider claim.

### Hand-painted package ownership / layering, 2026-10-09
User accepts soft hand-painted style with detailed objects. New asset package is additive under output/art-concepts/asset-pack and is not installed in frontend. State shells and items remain separate: cabinet content uses separate fuse/tag/photo layers, circuitry/terminal/legend text stays controlled to avoid generated answers. Clean R1 plus R2/R3off/on backgrounds remove baked props. Exact registration and readable overlays require a subsequent integration epoch; art-file completeness does not imply game QA.

### Hand-painted art acceptance boundary, 2026-10-09
Accept complete standalone84asset+5background package with per-image provenance and preserved revision originals. 32closeups and47transparent objects are actual file counts; new-image count does not equal all builtin calls because repairs/unused drafts exist. Game sources unchanged154 and no duplicate game suite. R3 wood-door cutouts differ from old metal-door panorama; clean room shells plus independent objects and deterministic overlays must be calibrated during later integration. Gallery static validation and selective25-image Main review are explicitly limited.

### Hand-painted integration design boundary, 2026-10-09
Use80newmapped PNGs and5clean backgrounds, omit4baked fullscene studies from actual rooms. Preserve asset pixel bytes; use runtime alpha-visible bounds and aspect-preserving drawing rather than stretching padded PNGs. R2/R3 lighting inherits existing progress.power_on; door/console device states remain server-driven. Generated empty writing/circuit areas receive deterministic discovery-bound overlays. All earlier archive/closeup/early-sequence gating behaviors retained; no backend migration or new model call.

## 2026-10-09 手绘运行素材接入验收

运行使用80对应PNG+5净背景，原84SVG作为历史成果保留；透明物件按alpha>16边界统一裁切并等比摆放。谜题文字/线路/设备符号依据后端已知状态绘制，避免生成图片成为错误线索来源。适配小屏时同步放大视觉操作板与输入区域以避免相邻热点重叠。规则、API、AI、schema及存档未变。

独立QA只重跑受影响前端与实际路线，不重复旧127后端套件。首轮QA未取消持有门禁卡而误期inspect，保留失败并以公开前置fixture补验未完成R3段；末轮仅补过渡完成后的桌面结算截图。联合范围不称单轮全绿，不相加重复记录。小幅管口错位/钟面纸纹接缝为非阻塞美术组合限制；不声称全部85素材审美验收、真人时长或真实模型质量。详情 evidence/integration/handpainted/accepted.json。

### 2026-10-14 final inspection readiness
Preserve server FINAL_CHECK submission requirement and puzzle answers. Expose explicit readiness operation in the current panel and keep device draft editing separate from inventory use; verify actual behavior before acceptance. Backend/storage/contracts remain unchanged unless a proven defect requires separate scope.

### 2026-10-14 terminal repair acceptance
Device buttons edit local sequence regardless of selected item; the installed console opens by inspect while an item remains selected. Explicit console start uses the existing exit_door interact affordance and preserves server FINAL_CHECK validation. Readiness text exposes device operation prerequisites, no password/solution. Existing local draft remains unsaved and clears on restore/reload; server stage/save compatibility unchanged. Independent focused verification accepted; older handpainted QA scopes remain historical, this repair adds the natural held-card path coverage.

### 2026-10-14 single save UI removal and archive deletion policy
Interpret user old-save removal as removing the obsolete single-slot game UI/list entries, keeping a single multi-moment archive interface. Do not silently purge historical data or break preserved legacy APIs. Per-archive delete requires explicit UI confirmation, only affects that session save_slots row, no current game/cursor reset; keep original legacy saves table outside this delete route. Endpoint uses existing POST+VersionRequest style and completed receipt-before-generation replay semantics; deletion can remove corrupt archive payload without reading it.

### 2026-10-14 scope control after user clarification
Only requested save management functionality is delivered: remove obsolete single-slot controls/list row and add archive-specific confirmed deletion. Existing responsive layout was only verified in computer Chrome emulation, not a newly added mobile product. No additional feature development or testing after accepted result; final docs/Git only. Delete preserves current game revision/generation and other snapshots; backend legacy data/API remain for compatibility without user-facing controls.

### 2026-10-14 repository visibility confirmation
GitHub API returned private=false. Main asked because original instruction required private; user explicitly replied 保留公开. Retain public repository and normal sync under that authorization. This does not authorize web hosting, deployment or Actions. No repository visibility mutation was made.

### 2026-10-18 walkthrough and AI preparation boundaries
Current walkthrough follows level3.4.0/schema1.4.0 with v4.2UI and latest panel fix. Keep actual puzzle solutions in internal reference documentation; do not pass the entire spoiler guide to a future model by default. Separate hard readiness/action gates from knowledge needed for intended inference; navigation/reordering/guessed solutions must be represented honestly. This epoch writes documentation only.

### 2026-10-18 preset input versus AI companion input
Treat default hints as v3.4 with mock provider: user chooses intensity and clicks directly; keep existing required API message by fixed neutral string, no schema expansion. Preserve DeepSeek/legacy input and settings without claiming new free-chat capability. Default hints rotate eligible topics from existing savedhintcount and supplement only observed/public-state guidance; currentstate must determine unfinished goals, never hidden answers. No extra mobile or conversation feature.

### 2026-10-18 hint compatibility and verification
Use existing hint_count for selection rotation, preserving snapshot/API/storage formats. Store final authority re-renders currentpublicstate; empty-ref procedure and circuit topics exclusive. Keep historical initialNO_HINT/firsttopic tests intact, explicitly superseded; focused new tests and4validoldregressions pass. Preset input removal does not imply realAI gained question-aware conversation.

### 2026-10-18 companion separation
RealAI question and recentconversation must enter newbounded companioncontext, not presetselector. Keep freepreset noinput/L123 unchanged; realmode hidespresetstrength and displays briefdialogue. Servertrusted reservedmode and independentfinalguard preserve authority; never let claimedusage/provider/trace choose bypass. Exactpaidpayloads from prior runs do not authorize new modelcalls; implement and verify offline first.

### 2026-10-18 companion interpretation and limits
Only explicit completeguess validity requests use local no-call reminders; ordinary knownnumeric background or operation-feedback questions remain discussable. Naturalreply acceptedhelp counts once without changing presetlevel, local/failed/replay does notcount. UI pagehistory4 is ephemeral, backend currentgenerationhistory3 survivesreload but restore isolates it. Syntheticprovider tests certify pipeline/security samples, not actual paidmodel quality or perfect semanticgrounding.

### 2026-10-18 paid test scope
Use actual gameAPI/Runtime/productionDeepSeekProvider with publiclegalfixture contexts and no toolactions. Capturewrapper records only outgoingmodelcontent and rawproviderreply/usage, no headers/credentials; complete originalmethod really sends request. CaseC02 adds actualacceptedfirstreply as boundedhistory. Budgetledger peakrate is conservative and not supplierinvoice; retain priorunknown charges without extra reconciliation. Stop on newlyunknownusage/modelmismatch/clearrawsolution. Localguesscontrol must0call/no-count. No bulkrepeat or extraLLMevaluator.

### 2026-10-18 retain real quality failures honestly
Do not equate acceptedAPIstatus or guardblock with answerquality. Preserve7initialraw/displayed replies and originalsourceepoch; onefixedC08 doesnotconvert oldfailures to passes. Publicfocusdetails require full name/id catalog toavoidfalseexclusivity. Currentstate/action/geometry needemptyrefs; bothruntime+Store enforcefocusedevidence refs without removingunknownrefguard. KeepCODE_ACCEPTED/technicalwording/directstyle as remainingweakness, no extra paidstyleexperiments. Costs conservativepeakupper from actualusage, not supplierbill.

### 2026-10-18 refine prose at source
Prefer naturalpublicstate summaries and question-sensitive localreasoning over forwarding internal codes/action instructions. Preserve provider rawnaturalanswer and guards, no extra rewrite model call or preset replacement. Followup context should distinguish explanation from repetition. Actualquality claims require raw/displayed paid samples; syntheticQA certifies pipeline boundaries only.

### 2026-10-18 preserve structured output boundary
Two actualformatfailures require requesting officialJSONmode, not accepting malformedoutput or auto-retrying. CompaniononlyoptionalCallLimitsflag leaves oldcallsdefaultunchanged. Factuallyvisiblecatalog alone does notsupporthypothesizeddate/numberrelations; proceduralanswers should receive onlyrelevantobservedfacts, while fullcatalognames remain forscopeaccuracy.

### 2026-10-18 limited actual quality acceptance
Accepttestedimplementation boundaries andQ05login improvement, notallmodelquality. Keepfirstfailedpaidbatch visible andlinkit topre-fixcandidate; never reclassifyit aftersourcefixes. First15suite andfixed3narrow are separateepochs. Stop at4newcalls, no retries or paidjudge; dialoguequalitygeneralization remains a limitation rather than fabricatedpass.

### 2026-10-18 generic next-step uses public actions
Genericnextstep anddeicticclarificationofit needonecurrentlylegalpublicstep, notalloldpuzzlefacts. Explicitrelations retainknowncitations. Exactdiscoveredclockdata may bediscussed without treatingit asassembledpassword; credential/inputcontexts remainblocked. Existingmanual UI clicksinspect directly, so model-side labels say点击物件查看 whilebackendaffordance labelsstaycompatible. Rejectiontraces retainonlyfourfixedcategories, no rejectedprose.


### 2026-10-23 v5.0 accepted engineering decisions
Use declarative generated data + server compilation/proof and request-bound rules over existing Store; separate v5 DB with marker precheck, no old-save migration; account Cookie+CSRF+object ownership, temporary BYOK and fixed provider; generic versioned hand-painted asset roles and server-known clue overlays; preserve classic route. Full alternatives/costs: docs/v5-build-plan.md ADR01-06. User chose strict paid evaluator gate: historical unknown charges retained, no new paid judgement until gate legitimately satisfied. No arbitrary script levels, new provider, imagegen, public deployment or Actions.
### 2026-10-23 v5 implementation integration decisions
Keep V2 additive and use per-request BoundStore; do not replace classic routes or mutable global rules. Runtime drawing requires CSP img-src blob: for Phaser decoding, while scripts remain self-only without eval/inline. Reject duplicate Origin and CSRF/auth-context headers rather than letting an HTTP stack choose a value. Authenticated CSRF is stable for one rotated identity, preventing a read-only tab refresh from invalidating another tab. Only successful real-provider model_calls1 turns enter the bounded companion dialogue; free presets/local zero-call reminders do not become model context. Keep generation6000/60 and companion600/20 as separate server-only scope profiles with full serialized-payload monetary caps before ledger reservation. Existing10CNY ledger and strict paid evaluator unknown gate are retained.

Owner experiments and independent QA have separate evidence epochs. The completed E1–E3 source40 map predates later header/history corrections and remains historical; unchanged scopes are not rerun mechanically. Evaluator gains a separate contract/registration loader reusing the old engine/reader, while old trusted contracts/freezes/results remain immutable. A runnable implementation checkpoint can be committed before final QA; its wording must explicitly say pending acceptance. No final version tag until the actual acceptance gates are met.


### 2026-10-23 v5 独立发现与真实失败的处理
规划状态容量在插入前检查，25000后仍为PROOF_UNKNOWN；观察/拿取使用权威状态清理失效特写；匿名CSRF在固定600秒内复用、logout先种匿名Cookie，不按IP共享或带凭据自动重试。资料顺序只在装置已观察且所有材料已发现后公开；冲突映射拒绝，不用隐藏覆盖顺序改变答案。正确定义hash和存档数据不重写，旧反例/失败记录不覆盖。
三次真实输出违反数量/额外字段/配方与前后房依赖规则。保持拒绝门，修复生成输入的显式数值、规则说明及对应规模教学示例，不在生产中本地修补稿件或退回假生成。Schema只移除注释title，保留真实title属性和全部校验约束；最大四字节Unicode输入即使长度合法，也不能覆盖原0.20元发送前费用上限。
有限评价只登记实际执行的合成DSL准入、越权拒绝和存档恢复来源。原命令的真实退出码保留，53项精确来源投影不包含未被该命令调用的生产提示服务，不能用此证明GEN-01；无语义模型判读时保留INSUFFICIENT_EVIDENCE。新真实复测必须另有明确有限授权，旧三次生成名额已使用，原unknown不清零、评价预算不挪用。

### 2026-10-23 从第二轮真实结果修正AI输入

一次有限追加授权对应一次执行：实际4次，A1失败后的A2只跳过，不拿来补测生成或重试伙伴。保留第二轮执行exit1、两个拒绝草稿和原A1全文；单房间成功不代表多房间质量或总体发布通过。按实际usage计算的费用上界和发送前预占分别记录，不把预占当实付。

资料ID在机器引用中保留，在伙伴自然语言标题中使用当前可见物件名称；异房已知资料只使用公开笔记顺序的中性中文序号，禁止为取名称而读取隐藏定义。已公开的组合顺序说明使用同样标签，按完整ID边界替换，避免C1/C10混淆；事实文本、规范clue_refs与调用者状态不变。原回复在原校验下仍应拒绝，合成名称替换仅作离线对照。选择修正上下文而不放宽输出保护，不改旧存档/规则/API。

生成教学针对实际失败补清puzzle-only锁依赖、映射的非空源与完整覆盖、真正跨房引用和按谜题计数的双资料要求；生产仍只接受原始模型草稿经严格编译/证明，不做本地修稿或假生成替代。新AI源码仅有8项定向离线证据，不把它描述为真实复测结果；未涉及的已有验证不重复执行，有限评价登记也不冒充生产提示质量评价。

### 2026-10-23 下一轮验证复用真实关卡

下一轮拟省去已成功G1的重复生成调用，只重测G2/G3和伙伴首答/追问。伙伴测试使用第二轮原始真实G1，绑定原稿、定义和witness哈希，在临时账户/数据库中经现有方法与实际API动作重建公开阶段。报告明确区分历史真实定义、当前隔离重建与新真实模型调用；不增加产品导入或生成失败回退功能，不修改旧稿或直接注入游戏状态。

伙伴测试不再依赖新G2/G3必须先成功，便于独立验证资料标题修复。A2仍依赖本轮真实成功A1；当前历史、临时身份、允许的提示计数变化与谜题事实分别核对。新增执行器在Key/账本/执行marker之前验证来源绑定的有限授权，准备阶段不制造授权。新的4次/0.50元只是待批准提案，不从上一轮跳过名额或付费评价额度中划转。

### 2026-10-24 第三轮结论与生成职责待决

实际4次已全部使用，两个生成拒绝和两个伙伴成功交付同时保留，不把执行exit1改写为通过。已明确约束仍被模型违反，正常finish与远低于6000的输出不支持单纯加输出额度；不放宽编译准入、不本地修坏稿或使用测试fixture补位，不自动付费重试。伙伴有限实际证据不等于全部风格、事实或教学质量通过。

Main整理两案供选择：A保留模型完整LevelDraft；B程序先定拓扑/依赖/槽位，AI一次生成主题与严格typed材料参数，仍由原编译证明和Store决定可玩。B会降低结构设计自由度，不能冒充已接受原方案的等价优化；docs/v5-generation-reliability-proposal.md仅DRAFT。选择前不改产品/正式规格/现有档案，也不隐含新的付费授权。

### 2026-10-24 ADR07 接受Host结构+AI内容参数

用户在解释结构自由度下降后明确选择“那就选项1”。接受可靠性提案B作为当前方向，正式合同落v5-build-plan.md第13节：Host控制房间/引用/依赖/配方/槽位，AI一次生成主题文本与typed数值/排列/映射参数，原编译/证明/Store保持权威。首版position_v1/mapping_v1两种资料结构族覆盖九种请求，共18变体但非18种拓扑；用参数驱动实际解法，保留独立extra参数而不只换文案。

选择理由是前三轮已出现明确指令仍被违反的全局配方/引用问题。代价是结构自由收敛与重复风险，叙事贴切/玩法质量仍要有限真实检验。禁止生产调用make_fixture，禁止坏填参修补/默认值/历史关卡fallback、自动重试或抬费用。新内容合同仅模型内部；公开v2、编译定义/存档格式、Key/供应商/账本/伙伴保护不改。旧证据和有限53-sourceClaim仍只证明旧登记范围，不冒充新生成路径QA。

本次选择是实施方向批准，不是新增付费授权。按R0→R1→R2→SOURCE STOP独立R3→普通提交推送推进；真实质量R4另需预检与有限授权。

### ADR-08 — 2026-10-24：把道具关系传给生成模型，不把结构证明当叙述证明
R4已真实通过两房普通/三房困难的准入及24/33次HTTP回放，但G3叙述要求不存在的资料袋，实际required_item是现有钥匙。缺口是manifest没有明确给模型这条道具关系；普通窄修只增加从真实引用派生的item_use槽位、use_item与不消耗语义，并要求叙述使用同一生成名称。输出合同、组装、编译、规则、API、Store及存档不变，不补写坏回复。
选择明确Host事实输入，保留AI主题/名称/谜面参数生成；没有引入付费语义判读器或本地猜测文本修复。独立AI QA完成当前纯输入合同联合验证，新增调用0；提示意图不是模型遵守证明，旧G3错误仍OPEN，补充后的实际叙述尚未复测。自动witness使用服务器答案，不代表真人解谜、时长或全面质量验收。


### ADR-09 — 2026-10-25：接受规则生成物件说明（方案B）

用户明确“选择方案b”。新内部模型合同升2.0.0，objects只允许name，Host从角色/引用/机制/配方生成说明；AI继续故事、氛围、名称及真正影响谜底的typed参数。原因是最新真实G3技术可执行、14物件/33HTTP EXIT，但模型仍写未实现的挂回操作，提示与结构证明不能代替语言事实判断。代价是物件文案自由度下降、模板重复及背景/名称的剩余语义风险。

选择独立v2适配层，严格v2先通过后才声明构造Host description并复用旧v1纯结构组装；不把非法2交旧1、不丢字段/补值/改raw或自动重试。旧v1产物和builder原样可复现，公开Draft/规则/API/Store/Key/费用/伙伴/素材不变，旧完整定义/hash/档案不重绘，无新持久日志字段。TXT0–TXT4按STOP/冻结/独立QA推进；本次方向选择不授予付费额度，不是实现或发布接受，第14节结构多样性继续后置。

### ADR-10 — 2026-10-26：在原B约束内拒绝有限明确的未支持背景操作
实际G3已证明Host说明正确而故事仍可要求归位。选择在严格v2校验后增加小范围拒绝守卫，story/room氛围的创作职责、字段/Schema/prompt及现规则/存档保持；不采用全字段关键词封禁、自动修稿或追加模型判读。有限当前义务/离楼条件与材料归还动作成对判断，局部否定/完成背景/历史失效引用须有保留反例。收益是已知明确错误不再被该路径放行；代价为可能增加拒绝、存在未知说法误漏判，不能保证生成率或所有语义。精确例表/Owner/NG任务和证据门见narrative-guard/plan.json；本轮0付费，旧报告/真实422保持历史，不追改。

### ADR-11 — 2026-10-27：澄清每对象JSON键唯一，不修复无效模型回复

最新实际调用在原strict_json因DUPLICATE_KEY正确拒绝，后续Schema/故事守卫未运行。现有提示只笼统要求严格JSON，普通窄修在生成提示明确“同一对象内每个键一次，不同对象可各自含name”和只返回最终完整对象。保持原字段、编排和AI创作职责，拒绝端不修改，不去重、选最后值或重试。代价是请求略变长，不能保证模型遵守；7项既有定向合成与新完整body纯计量仅验证边界，实际降低格式失败率仍无证据。历史实际失败/费用/诊断保持，0付费、无结构扩展。

### ADR-12 — 2026-10-27：有限F/R结构目录与ID无关签名

在已接受的多骨架路线内，SD0选择原forward与reverse两结构：R反转谜题机制链，按原每房题数重新分房，key首房不锁、relation在首item后发现，基础code/extra材料跟题迁移。九组合静态容量满足原上限；实际可解仍须原证明，无solver上限豁免。

内容JSON形状/typed值域不变，保留2.0.0并新增结构目录1.0.0和R的-sv1-reverse ID。旧seed0/1保留原F/ID，旧18schema/builder不改，新36目录单列，不称36拓扑；公开API/Draft/规则/存档/DB版本不变，旧完整定义不重造。相比另起content3适配层，这减少重复转换，代价是消费者须区分格式版本与扩展目录版本。

签名用唯一链拓扑rank、材料真实使用关系、锁及独立位置载荷，排除原ID/family/recipe/文案/参数；保留unused/decoy重数。必须以变形不变性和实际witness机制先后作双重证据，不能拿不同hash或资料族标签充数。无公开seed、近期避重、新存储或付费授权；随机可重复、叙事风险与人类体验限制保持。独立SD0读审只支持设计冻结，不是产品QA。

### ADR-12实施收口（2026-10-27，有限联合验收）
按既定F/R细案落地，不扩大结构范围。独立75项/36原证明EXIT及新旧存档通过；Canvas采用首轮R1与QA-only窄补R3联合证据，失败保留，原产品未因QA变更。有限两骨架允许重复；四种2000四字节3hard主题均保持原cap预发送拒绝，未通过提高预算扩大能力。签名和合成通关不代替真实模型语义或真人难度。证据结构多样性accepted.json/qa/result.json，普通Git交付不代表V5整体发布。

### 2026-10-28 用户调整开发与验收节奏

按完整功能阶段推进，阶段内普通实现、修复自主完成；稳定后集中必要验证与独立复核，集中提交推送。取消逐小步候选封存、广域重复审计和仅同步回执的额外提交。对用户报告以可体验功能和实际阻塞为主，大阶段完成后提供入口、体验步骤和重要限制，集中检查效果。此调整不改变现有功能范围、数据保护或付费额度授权。


### 2026-10-28 主题呈现与专属素材分阶段完善

用户给出的实际主题为“雨夜里的天文社旧活动室，寻找封存的观测记录”。源码确认主题已传入模型，AI标题/故事与房间文字已有保存，但玩法页缺少故事和原主题展示；Host背景仍是三套通用实验室素材。当前按反馈修复等待指针、补齐公开主题链路和界面；下一完整阶段交付雨夜天文社专属背景/物件/特写与状态资源包，并接入主题资源选择。复用现有规则/API/存档，不把界面呈现改进当作真实模型质量证明；各阶段稳定后集中必要验证与提交。


### 2026-10-28 优先补齐最小评价与观测

依据用户明确要求，在主题资源包之前补齐可观察标准、预期/实际值及运行来源；内部生成事件只记录实际阶段和受控原因，复用现有SQLite/检查入口与本机只读查看。保持公开错误语义、准入、费用和旧数据行为。采用一张检查说明和必要实际结果，不恢复逐小步封条；本人/真实同伴核条待真实完成，旧评价登记不自动刷新。

### 2026-10-29 手绘重建与桌面范围

用户授权修复4项未达标并重建美术，随后要求删除整个项目的手机版本相关内容。采用桌面1280×720/1920×1080，移除经典/V5手机布局、触屏特化、虚拟键盘配置和可执行手机测试路径；共用鼠标事件、电脑窗口适配保留。历史原始证据与封存快照保留，不代表当前支持。美术用内置imagegen制作15张手绘原图，新增v2路径保留原版；同一高分物件原图用于场景和特写，避免身份漂移与无效重复生成。四个公开completed态仍由真实状态驱动；不改后端/生成/API/存档，项目真实模型付费调用0。

### 2026-10-28 视觉阶段交接方案

按用户要求编制独立的前端/美术UI执行计划，供其他对话接手。默认一个主实施对话统一设计、素材与代码；只有确需并行时才划定写入路径，不要求拆成两个对话。选用独立主题包和前端视觉映射，因为旧generated-catalog.json被后端读取，修改原ID或含义会扩大到生成/存档兼容范围。首包雨夜天文社，未知主题明确回退；本轮只编计划，尚未制作或接入。

### 2026-10-28 固定证据目录与真人检查周期

按用户明确要求，evidence/project/作为唯一整理/提交入口，新证据随实际执行持续保存，不等阶段末才开始。自动结果、安全日志导出、评价标准/结果和技术复核按阶段分类；真人原话、过程、结论与用户原截图独立按轮追加。每个大阶段结束明确邀请本人检查效果，提供入口和短步骤，未收到真实结论保持未核。

旧证据允许迁移归档，先以原字节副本集中代表性公开结果；固定引用原件保留兼容，阶段元数据记录来源和导入时间。日志源数据库与评价器代码不搬入归档。当前历史截图仅证明修复前反馈，不当新阶段接受。Main汇总索引不当新执行，不刷新旧评价pin，0新增付费。

### 2026-10-30 四主题预制素材库与通用角色共享

用户要求先准备主题美术，并实际选择图书馆档案、化学实验室、计算机机房、校园广播室。每类制作三房背景、两种资料和终端两态，共28新原图，保留天文社；通用钥匙/柜体/供电箱/控制板共享，避免重复制作相同功能外观。预制主题按已保存文字中的明确词稳定选择；同关卡重开不换皮，混合描述取最先出现的明确主题，未知继续通用图。

复用既有主题manifest、六角色、状态/特写与按房加载，不改后端、机械规则、AI、API、存档和数据库。素材库覆盖有限校园主题族，不声称能逐句画出自由描述的所有细节。原图、真实提示和数量单列归档；内置生图不冒充项目API付费或免费调用。本人审美与实际玩法效果在整批交付后确认。

### 2026-10-30 同主题素材候选与外观稳定性

按用户“继续增加素材”，扩充现有五类主题内部背景/布局、资料和设备外观，不增主题或玩法。每个背景绑定独立槽位，设备以family成对；资料先确定语义类别再稳定选候选。以公开关卡created_at筛选新增候选、level_id/物件ID选择，保留旧关卡外观，不加后端或存档字段。为避免FNV低位在二选一时让所有房间同步换皮，候选索引混合高低位；不改变既有stableHash接口。有限组合仍可重复。新增31张内置生图原图，原图像素不修改、特写共源；项目真实模型调用0，审美与实际体验待本人检查。

### 2026-10-30 当前创建UI只选已有主题

用户明确要求不再手动输入校园主题。采用五项原生选择框并默认雨夜天文社，提交原有theme字符串；将创建范围与已有美术覆盖对齐。保持后端合同和旧自定义关卡兼容，不扩成API限制、重新生成或新素材制作。

### 2026-10-30 人工创建次数与在途任务分开

按用户要求，取消每10分钟3次、每天10次的累计生成次数限制，历史失败不再挡住新的手动请求；保留历史任务和每用户1/global2在途及幂等。费用保护与代理有限付费授权不变；不靠清库、改时间或放松内容准入解决次数问题。当前最近三次为narrative阶段拒绝，具体文案未知，质量问题尚未修复。

### 2026-10-30 生成可靠性：先把规则明确告诉模型

旧prompt要求装置名称以载体词为主体，实际validator要求后缀结尾；用共源name_requirements对齐指导，并细分纯code诊断，保持原准入集合。旧三次narrative拒绝无具体原稿，细因未知。拟用改进后六个有限真实样本检查五主题普通与一个困难案例，最多6次/1元，预检时尚未授权；随后用户明确批准并完成6/6准入及规则EXIT回放（仅此受控批次）；不重复收费测试旧prompt，不作小样本普遍成功率或因果改善结论。

### 2026-10-30 登录选择本机已有账号名

用户明确要求自动选择已有用户名以便实测账号安全，采用匿名csrf附带可选usernames数组，按字母列出本机用户名，默认首项；未登录可见名称是本轮明确允许的便利行为，不扩展到其他用户ID或私人数据。复用原认证路线和20路由，选择名字不登录，密码仍本人输入且在切换/提交后清空，不保存。注册保留手填，原密码/CSRF/限频/会话/归属保持。

- 2026-11-02：用户选择“保守核账方向”并要求开始解决。本轮仅准备固定三目标的默认只读工具及受控评价恢复入口；三笔完整0.110616元上界继续计入、NULL用量和原始失败证据不改。实际改账须在具体dry-run差异提交后取得批准，新增真实评价另需有限次数/金额授权，不因接管成功而授权。原provider/共享10元cap/安装pin和当前71源登记保持，不能把核账闭合写成用量已知。
- 2026-11-02：本人已反馈所给接管操作“操作全部成功”，并解释程序约束合法结构、AI提供结果多样性、存档保存生成结果。按本人原话记录停启读档/经典版切换及解释成功；未附截图，也没有对应这次操作的匹配自动图，因此保留缺图并只链接旧C3自动证据作辅助。该反馈不扩展为同伴/教师签字、语义评价PASS或整版发布接受。

- 2026-11-02：本人具体批准核账及最多3次/0.40元后，Main完成保守闭合和C1-C3真实各1次评价，3/3 PASS；估算0.02607224元，3次名额已用尽。历史实际用量未知与完整0.110616元上界不改，unknown0/reserved0不等于核实旧账单；有限PASS不扩大为全版本、安全绝对性、模型普遍质量或人签。当前技术结果待本人核对。
