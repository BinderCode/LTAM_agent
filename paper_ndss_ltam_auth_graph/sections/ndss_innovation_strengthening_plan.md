# NDSS 创新点强化与实质改进方案

生成日期：2026-06-12

范围：本文档是 Method/Review 阶段后的中文修订计划，不是完整论文正文，不包含 abstract、introduction 或 full paper。它把当前 LTAM 工作重新组织成更可防守的 NDSS 系统安全贡献，并明确区分已有代码基础、待补工程机制和应收缩的论文 claim。

## 1. 总体判断

当前 idea 有进入 NDSS systems/security 叙事的潜力，但按现状直接投稿风险很高。最危险的审稿质疑不是“问题不重要”，而是“这是不是把 SGX、provenance graph、MAC、capability token、CTI sharing 拼在一起”。如果论文继续以 “SGX-Protected Personalized Authorization Graph” 作为主要卖点，审稿人很容易把它归类为 AuthGraph/SEAgent/PACT/AIP 之后的组合式增量。

可以强化成 NDSS 贡献的核心点是：LTAM 不是图日志，也不是单次 tool-call guard，而是一个受控 agent runtime 内的 trusted runtime enforcement loop。这个 loop 强制所有 side-effecting actions 先被 Tool Broker canonicalize，再由 LTAM 根据 delegation-bound ActionToken、receipt-admissible authorization graph、static rules 和 personalized chain drift 检查，在执行前阻断 chain-level authorization laundering。这个定位足够系统，也足够安全，但必须有完整 mediation、receipt admissibility、authority transition semantics 和强 baseline 对比支撑。

应该收缩或放弃的 claim：

- 不要声称 SGX 让 LLM 推理安全。只能说 SGX/TEE 保护本地授权状态、密钥、receipt 签名、撤销状态和 enforcement decision。
- 不要把 ActionToken 写成新型 capability credential。更稳妥的说法是：ActionToken 是 LTAM runtime 内部的 delegation-bound action authorization object，继承 Quire/Macaroons/OAuth token exchange 的思想，但用于多 Agent side-effecting action enforcement。
- 不要把 federated pattern reuse 放成第一贡献。当前 `innovation_3_federated_attack_patterns/` 基本还是 planned responsibilities，适合做第三/辅助贡献；如果来不及实现 poisoning/privacy 实验，应降级为 optional extension。
- 不要说 Personal Authorization Graph 已经是完整带权图。当前主图边权只有 `normal_count`、`violation_count`、`last_seen_ts`、`evidence_refs`；用户偏好 overlay 已有基础，但 time decay、stability/risk score、revocation precedence 还需要打通到主 graph/update/enforcement。

当前已有代码基础：

- ActionToken lineage 和 ExecutionReceipt 最小实现：`src/ltam/innovation_1_personal_authorization_graph/actiontoken/`。
- 最小 Personal Authorization Graph、trace projection、query、profile、user preference overlay：`src/ltam/innovation_1_personal_authorization_graph/`。
- Hybrid enforcement 的 schema、static policy、path policy、drift/dataflow/laundering detector、personalized checker、decision receipt：`src/ltam/innovation_2_hybrid_enforcement/`。
- 离线评估报告已经覆盖 A2ASecBench、AgentLAB、FinBot CTF、pajaMAS：`data/reports/hybrid_enforcement_full_eval_summary.md`。
- 本轮验证命令 `PYTHONPATH=/data/bz/multiagent/LTAM_agent/src:/data/bz/multiagent/LTAM_agent pytest -q /data/bz/multiagent/LTAM_agent/tests` 结果为 `79 passed`。

当前必须补的关键空洞：

- `src/ltam/broker/canonical_action.py`、`src/ltam/broker/tool_broker.py`、`src/ltam/shared/runtime/ltam_service.py` 仍基本是占位文档，complete mediation 还没有工程实现。
- `src/ltam/shared/runtime/attestation.py`、`storage.py` 仍是占位，不能声称真实 SGX sealed storage / attestation 已实现。
- `src/ltam/innovation_3_federated_attack_patterns/` 仍是占位，不能把联邦模式库作为已完成系统贡献。
- `graph_update.py` 仍是占位，receipt-admissible graph update 还没有形成唯一更新入口。

## 2. 重新包装后的一句话 Thesis

强攻击性版本：

> LTAM shows that chain-level authorization laundering in multi-agent LLM systems cannot be solved by prompt guards, single-call filters, or static MAC alone; it requires trusted runtime enforcement that binds every side-effecting action to canonicalized delegation lineage, receipt-admissible authorization state, and personalized cross-agent authority-transition checks before execution.

稳健保守版本：

> LTAM is a trusted runtime enforcement layer for controlled multi-agent systems that canonicalizes side-effecting tool actions, binds them to delegation-aware ActionTokens and signed receipts, and uses a receipt-admissible personalized authorization graph to reduce chain-level authorization laundering before external effects occur.

最推荐版本：

> LTAM prevents chain-level authorization laundering in controlled multi-agent LLM systems by making side-effecting actions executable only after trusted runtime enforcement over canonical action lineage, receipt-admissible personalized authorization history, and explicit cross-agent authority-transition rules.

推荐版本的好处是把 novelty 锚定到四个关键词：controlled multi-agent system、side-effecting action、trusted runtime enforcement、chain-level authorization laundering。它不夸大 SGX，不把 token/graph 单独吹成新理论，也给完整 mediation 留出明确系统模型。

## 3. 三个可防守的贡献点

| 贡献 | 要解决的系统安全问题 | 为什么已有工作没有完全解决 | 本文机制 | 需要证明的实验 | 代码映射 |
|---|---|---|---|---|---|
| C1: Receipt-Admissible Authorization State | 普通日志、agent message、tool output 都可被伪造或遗漏，不能作为授权图更新依据。 | AuthGraph/PACT/UNICORN 使用 provenance 或 graph reasoning，但本文需要强调“授权状态只能由 LTAM 签名 receipt 更新”。AIP 提供 delegation token，但不维护 personalized authorization memory。 | 只有 ExecutionReceipt、DecisionReceipt、FeedbackReceipt/FeedbackEvent 经 LTAM 验签后才可更新图；每次更新记录 graph snapshot/version、token lineage hash、canonical action hash。 | tamper/replay/reorder/drop receipt 测试；no-receipt ablation；lineage reconstruction rate；forgery rejection rate。 | 已有：`actiontoken/receipt.py`、`schemas.py`、`decision_engine.py`。需补：`graph_update.py`、`trusted_trace_store.py` 的 receipt 验签入口、DecisionReceipt verify、FeedbackReceipt schema。 |
| C2: Cross-Agent Authority Transition Enforcement | “单步合法、全链越权”发生在 agent chain 的 authority transition，而不是单个 tool call。 | SEAgent 强在 MAC/IFC；PACT 强在 argument provenance；AuthGraph 强在当前执行图 alignment；它们不天然给出用户个性化 normality、no-permission-union、on-behalf-of 和历史 drift 的统一执行前闭环。 | 定义 Authority Transition Graph：root capability -> delegation -> on-behalf-of -> action -> resource -> destination。静态规则做 safety floor，动态图检测 scope/resource/destination/action drift、permission union、attribution laundering。 | static-only vs full；SEAgent-style vs full；PACT-style vs full；AuthGraph-style current graph vs persistent personalized graph；responsible edge F1。 | 已有：`static_policy.py`、`dataflow_detector.py`、`privilege_laundering_detector.py`、`drift_detector.py`、`personalized_policy_checker.py`。需补：形式化 authority semantics、responsible subgraph certificate、broker 接入。 |
| C3: Privacy-Preserving Escalation Reuse as Advisory Evidence | 一个客户端发现的 laundering pattern 是否能帮助其他客户端，同时不泄漏 prompt、文件路径、收件人、文件内容。 | MISP/STIX/TAXII 是通用 CTI；UNICORN 是系统 provenance anomaly；它们不定义 agent-role chain/action-chain/resource-drift 的最小可共享摘要。 | 从 responsible subgraph 抽象 agent-specific escalation pattern，云端去重/聚类/签名，端侧只把 pattern 当风险证据，不能授予权限。 | variant generalization；poisoned pattern rejection；summary leakage audit；no-fed ablation。 | 当前基本占位：`risk_pattern.py`、`pattern_repository.py`、`pattern_matcher.py`、`pattern_update.py`。建议作为辅助贡献，若实现不足则降级。 |

## 4. 不是简单组合的论证

### 为什么不是 SGX + provenance log

如果只说“把 provenance log 放进 SGX”，会被拒。SGX 保护日志不是 NDSS 足够强的贡献，而且 AuthGraph/UNICORN 已经会让 reviewer 认为 graph/provenance 很常见。

站得住的机制是：Personal Authorization Graph 不是日志，而是 receipt-admissible authorization state。图更新必须满足：

```text
Update(G_u, event) is valid only if
  event is a verified LTAM receipt or verified LTAM feedback receipt,
  event commits to token lineage,
  event commits to canonical action hash,
  event advances monotonic graph version,
  event is not revoked, replayed, or stale.
```

论文中应写成 safety invariant，而不是实现细节。系统中要补 `GraphUpdateValidator`，拒绝无签名、错 lineage、错 canonical hash、旧 graph version 的更新。实验中要做 ordinary log forgery、receipt replay、receipt reorder、drop denied receipt 的对比。

### 为什么不是 MAC + graph anomaly detection

如果动态图只是“MAC 后面加异常检测”，会被 SEAgent 和 UNICORN 撞得很疼。MAC/IFC 负责硬边界，graph anomaly 负责行为偏离；但本文真正要 claim 的是“authorization transition is personalized and receipt-backed”。

补强点：

- 静态规则只定义不可越过的安全地板：无 token、scope mismatch、敏感外发、缺少 on-behalf-of、危险 shell。
- Personalized graph 只在地板之上降低确认负担或发现用户特定 drift；它不能覆盖 static DENY。
- 必须展示 MAC 放行或过拦的场景：例如 `researcher -> file_agent -> email_agent` 对一个用户是正常汇报链，对另一个用户是异常外发链；SEAgent-style label 难以同时低误报和阻断。

### 为什么不是 tool-call guard + user history

这是最大包装风险。单次 tool-call guard 也能看 action/resource/destination，再加 user history 就像缓存。

本文必须把 enforcement unit 从 call 改成 chain：

```text
pi = RootCapability -> agent_role_chain -> on_behalf_of
   -> action_type -> resource_label -> data_source_class -> destination_class
```

风险不是 `send_email`，而是 `read_private -> delegate -> derived_content -> send_external`。系统输出也不能只有 allow/deny，必须输出 laundering-critical edge/subgraph，证明它定位到“哪个 transition 使链路越权”。

### 为什么不是 CTI sharing + agent traces

联邦部分如果只是“分享攻击摘要”，会被 MISP/STIX/TAXII 覆盖。它只有在和 responsible subgraph 绑定时才有新意：

- 输入不是普通 trace，而是 LTAM 责任子图。
- 摘要不是 IoC，而是 agent-role chain/action-chain/resource-destination drift。
- 端侧 pattern 只能增加 risk，不能授予新权限，不能覆盖本地撤销。
- 必须评估 privacy/poisoning，否则降级为 secondary contribution。

## 5. 必须补强的系统机制

### P0: 不补大概率会被拒

| 机制 | 为什么是审稿风险 | 论文中如何写 | 系统中如何实现 | 实验中如何证明 | 文件路径 |
|---|---|---|---|---|---|
| Complete mediation invariant | 如果 agent 能绕过 broker，LTAM 无意义。 | 明确 system model：所有真实副作用工具凭证只在 Broker/adapter；无 token 工具拒绝。 | 实现 `CanonicalAction`、`ToolBroker.authorize_and_execute()`、adapter token verification；agent runtime 不持 credential。 | broker bypass tests、missing token tests、direct adapter call rejection。 | `src/ltam/broker/canonical_action.py`、`tool_broker.py`、`tests/test_tool_broker.py`、`tests/test_external_adapters.py` |
| Minimal SGX TCB boundary | 当前 `ltam_service.py`/`attestation.py`/`storage.py` 是占位，不能强 claim。 | 写清 SGX 只保护 keys、receipt signing、revocation、graph version、decision state；Broker 可不在 enclave，但其 canonicalization 必须被验证。 | `LTAMService` 封装 decision/token/receipt/update；`storage.py` 做 sealed-state interface；`attestation.py` 做模拟 quote/version policy。 | no-SGX tamper comparison、sealed-state rollback simulation、latency/memory overhead。 | `src/ltam/shared/runtime/ltam_service.py`、`attestation.py`、`storage.py` |
| Broker canonicalization verification | Broker 是安全关键点，若恶意改 label/destination，LTAM 会被喂错对象。 | 把 Broker 写成 untrusted normalizer + LTAM verifier，或 trusted shim。推荐前者更稳。 | canonical action 包含 raw envelope hash、normalized fields、normalizer version、adapter id；LTAM 复算/校验 taxonomy 和 forbidden downgrades。 | malicious canonicalization tests：private->public、external->local、send->read、参数哈希替换。 | `broker/canonical_action.py`、`broker/action_taxonomy.py`、`tests/test_canonical_action.py` |
| Exact ActionToken binding | 当前 token 有 `canonical_action_hash`/`params_hash`，但 canonical action schema 缺失。 | 默认 one token authorizes one canonical action；bounded family 只作为 optional policy。 | ActionToken 必须绑定 tool id、action type、resource labels、destination class、argument role hash、expiry、nonce、graph snapshot id。 | replay/substitution/scope expansion/token reuse tests。 | `actiontoken/schemas.py`、`token_lineage.py`、`tests/test_token_lineage.py` |
| Receipt/Decision/Feedback admissibility | 当前 DecisionReceipt 有签名生成但缺 verify；FeedbackEvent 不是 signed receipt；`graph_update.py` 占位。 | 定义 receipt-admissible graph invariant。 | 新增 `ReceiptAdmissibilityChecker` 和 `FeedbackReceipt` 或签名 FeedbackEvent；所有 graph update 走统一 validator。 | forged feedback、dropped denied decision、reordered receipt、wrong graph snapshot tests。 | `actiontoken/receipt.py`、`innovation_2_hybrid_enforcement/schemas.py`、`graph_update.py`、`trusted_trace_store.py` |
| No-permission-union / on-behalf-of formal semantics | 现在有规则检测，但还没有形式化 effective authority。 | 定义 `effective_authority(chain) = intersection/attenuation(root, delegations, on_behalf_of)`，禁止 peer union unless explicit. | BranchContext 增加 authority source、delegation edge ids、allowed joint capability；detector 输出具体 union point。 | peer A file + peer B email 的 permission union 攻击；attribution laundering。 | `schemas.py`、`privilege_laundering_detector.py`、`tests/test_privilege_laundering_detector.py` |
| Cold-start and mistaken approval recovery | 个性化图会被质疑学坏。 | 静态规则和 negative feedback precedence 不被 normality 覆盖。 | `UserEdgePreference` 已有 deny/revoke/incident 权重；需要把 revocation precedence 接入 DecisionEngine 和 graph update。 | cold/warm/post-revoke 曲线；mistaken approval 后一次 revoke 恢复。 | `user_preference_schema.py`、`preference_update.py`、`personalized_policy_checker.py` |
| Risk score calibration/sensitivity | 当前 `risk_score=sum(findings)` 是规则叠加，容易被说拍脑袋。 | 说成 interpretable deterministic policy score，并报告 sensitivity，而不是学习模型。 | 配置化权重、阈值 sweep、每个 finding contribution 可导出。 | tau/threshold sweep，ASR/FPR/confirmation tradeoff 曲线。 | `policy_config.py`、`decision_engine.py`、`scripts/evaluate_hybrid_enforcement.py` |
| AuthGraph/SEAgent/PACT/AIP fair comparison | 没有最近邻 baseline，novelty 很难过。 | 在 method/eval 前明确“我们不 claim 取代它们，而是补 persistent personalized receipt-backed enforcement”。 | 实现 style baselines 或 artifact-based baselines；AIP-style token-only 至少必须有。 | static-only、AIP-style token-only、SEAgent-style MAC、PACT-style argument provenance、AuthGraph-style current graph 对照。 | `baselines.json`、`scripts/evaluate_hybrid_enforcement.py`、新增 `src/ltam/baselines/` |

### P1: 修了显著增强

| 机制 | 论文收益 | 系统任务 | 实验 |
|---|---|---|---|
| Responsible Subgraph Certificate | 把“解释”变成安全对象，支撑反馈和联邦摘要。 | 在 `DecisionResult` 中加入 `responsible_edges`、`minimal_subgraph_hash`、`primary_transition`。 | responsible edge precision/recall/F1。 |
| Graph weights v2 | 让 Personal Authorization Graph 名副其实。 | `EdgeWeight` 增加 confirm/reject/revoke/incident/time_decay/stability/risk。 | personalization convergence、confirmation reduction。 |
| External adapter contract | 证明工具会验 token。 | adapter 统一实现 `verify_action_token()`、`execute_with_token()`。 | missing/wrong/expired token rejection。 |
| Data split and leakage controls | 避免图学习和测试同源泄漏。 | evaluation 脚本显式 train/test split by task/user/time。 | train-on-history/test-on-future。 |
| Baseline citation repair | AIP/AgentSpec/ToolSafe 等已验证但未进 `references.bib`。 | 加入 refs 后再在正文引用。 | related work/baseline completeness。 |

### P2: 可选增强

| 机制 | 价值 | 风险 |
|---|---|---|
| Federated repository full implementation | 可以形成第三贡献。 | privacy/poisoning 实验会吞时间，不完整反而拖累论文。 |
| Real SGX/Gramine prototype | 提高系统可信度。 | 迁移成本高；若只模拟，应诚实写 simulated enclave boundary。 |
| Enterprise IAM/OAuth integration discussion | 让系统模型更可信。 | 不能变成无实现的大而全方案。 |
| Non-academic cross-agent incident motivation | 加强问题现实性。 | 只能作 motivation，不能当 baseline。 |

## 6. 建议新增或重命名的核心抽象

| 抽象名 | 定义 | 输入/输出 | 安全性质 | 模块映射 | 表述边界 |
|---|---|---|---|---|---|
| Receipt-Admissible Authorization Graph | 只能由 LTAM 验签 receipt/feedback 更新的本地授权图状态。 | 输入：ExecutionReceipt、DecisionReceipt、FeedbackReceipt；输出：versioned graph update。 | 抗伪造、抗无证更新、支持 replay/reorder 检测。 | `authorization_graph.py`、`graph_update.py`、`trusted_trace_store.py`。 | 不说是全新 provenance graph；强调 admissibility 和 pre-execution enforcement。 |
| Authority Transition Graph | 当前候选链的临时授权转移图。 | 输入：RootCapability、delegation lineage、canonical action；输出：candidate path and transition labels。 | 定义 no-permission-union、on-behalf-of、scope attenuation。 | `DecisionRequest`、`BranchContext`、`privilege_laundering_detector.py`。 | 不说发明 delegation；说把 delegation 用于 LLM-agent side-effect enforcement。 |
| Laundering-Critical Edge | 使局部合法链变为全局越权的最小 transition。 | 输入：findings、profile、branch actions；输出：edge ids/subgraph hash。 | 可解释、可审计、可绑定用户反馈。 | 新增 `responsible_subgraph.py` 或扩展 `downgrade.py`。 | 不说解释一定等于真实意图，只说定位 policy-critical transition。 |
| Delegation-Bound ActionToken | 绑定 canonical action 和 delegation lineage 的一次性执行授权。 | 输入：canonical action hash、parent token、scope；输出：ActionToken。 | action binding、lineage binding、scope attenuation、replay resistance。 | `actiontoken/schemas.py`、`token_lineage.py`。 | 不把它包装成替代 Macaroons/OAuth 的新 token 标准。 |
| Execution-Backed Feedback Update | 用户确认/拒绝/撤销必须绑定到已裁决链路和 receipt。 | 输入：DecisionResult、feedback、token lineage；输出：signed feedback event/update。 | 防止攻击者伪造“用户已确认”；支持错误批准恢复。 | `feedback_event.py`、`preference_update.py`。 | 不声称用户永远正确；强调 negative feedback precedence。 |
| Pattern-Advisory Escalation Summary | 从责任子图抽象出的跨客户端风险提示。 | 输入：responsible subgraph；输出：signed risk pattern update。 | 不含 raw prompt/path/content；只能增加风险，不能授予权限。 | `innovation_3_federated_attack_patterns/`。 | 若实现不足，降级为未来扩展。 |

## 7. 方法部分重构建议

### 7.1 System and Threat Model

这一节要证明：LLM、agent、tool output、ordinary logs 都不可信；可信根只有 LTAM 的密钥、签名、sealed state、policy state 和 decision path。必须给出 controlled runtime 假设：agent 不持有 raw credentials，side-effecting tool 只能经 Broker/adapter。

要给出的定义/图：trusted/untrusted component table、complete mediation invariant、out-of-scope list。

不能过度声称：不要说保护恶意 OS 下所有攻击；不要说未经 broker 接入的工具也能防。

### 7.2 Design Goals

这一节要证明：目标不是 prompt injection general defense，而是 side-effecting action authorization。

要给出的目标：G1 complete mediation、G2 lineage binding、G3 receipt admissibility、G4 no implicit permission union、G5 drift-sensitive enforcement、G6 revocation precedence、G7 privacy-preserving advisory sharing。

不能过度声称：不要把 confirmation 全算成 hard block；要区分 DENY 和 REQUIRE_CONFIRM。

### 7.3 Authority Transition Semantics

这一节要证明：Cross-Agent Privilege Laundering 是 chain property。

要给出的定义：agent role chain、on-behalf-of、effective authority、scope attenuation、permission union、scope drift、resource drift、destination drift、semantic action drift。

建议给一个小形式化：

```text
violate(pi) iff local_ok(s_i) for all steps,
  but composed_authority(pi) exceeds root_capability or approved joint scope.
```

不能过度声称：不要说自然语言意图被完全理解；只对 canonical labels 和 policy fields 做判断。

### 7.4 LTAM Trusted Runtime

这一节要证明：LTAM 是 reference monitor，Broker 是 canonicalization boundary，External Tools 验 token。

要给出的算法/图：ActionToken lifecycle、DecisionReceipt lifecycle、adapter token verification flow。

不能过度声称：当前如果没有真实 SGX，只能说 implementation simulates enclave-held keys and sealed-state interface, with SGX porting boundary。

### 7.5 Receipt-Admissible Graph Update

这一节要证明：图不是日志，是授权状态。

要给出的定义/算法：

- admissible event predicate；
- graph version monotonicity；
- update_from_verified_receipt；
- negative feedback precedence；
- revocation override。

不能过度声称：当前主图还不是完整带权图，必须在系统中补 EdgeWeight v2 后再 claim time decay/risk score。

### 7.6 Hybrid Enforcement Algorithm

这一节要证明：static rules 和 dynamic graph 各自作用明确。

要给出的算法：`AuthorizeCanonicalAction(c, L, rc, G_u, P_static, P_fed)`。步骤必须包括 token verify、canonical action verify、static floor、graph profile、personal overlay、drift/dataflow/laundering detectors、risk aggregation、decision receipt。

不能过度声称：动态图不能覆盖 static hard deny；allowlist 只能降低风险。

### 7.7 Responsible Subgraph Extraction

这一节要证明：系统不仅阻断，还能定位 responsible edge，支持反馈和联邦摘要。

要给出的算法：从 blocked/confirmed escalation action 回溯 delegation、on_behalf_of、derived_from、read/write/send edges，选取贡献最大的最小子图。

不能过度声称：responsible subgraph 是 policy-responsible，不是对攻击者心理意图的证明。

### 7.8 Federated Pattern Reuse

这一节要证明：共享的是抽象风险模式，不是 raw user data。

要给出的 schema：source_type、agent_role_chain、action_chain、resource_label、destination_class、scope_drift、outcome、lineage_pattern_hash、confidence、signature。

不能过度声称：cloud repo 不是可信 policy oracle；pattern 只能增加风险，不能授予权限。

### 7.9 Security Properties and Limitations

这一节要证明：作者知道边界在哪里。

必须包含：complete mediation under system assumptions、lineage/action binding、receipt-admissible updates、revocation precedence、privacy exclusion。限制包括 SGX side channels、DoS、unbrokered tools、LLM intent ambiguity、cold start、误确认。

## 8. 代码级改进路线

### 8.1 论文必须完成的 backlog

| 优先级 | 文件 | 当前状态 | 任务 | 测试 |
|---|---|---|---|---|
| P0 | `src/ltam/broker/canonical_action.py` | 占位 | 定义 `CanonicalAction`、`ActionEnvelope`、`argument_roles`、`envelope_hash`、`normalizer_version`、`side_effect_level`。 | 新增 `tests/test_canonical_action.py` |
| P0 | `src/ltam/broker/tool_broker.py` | 占位 | 实现 `canonicalize()`, `request_authorization()`, `execute_with_token()`；执行前复算 hash，拒绝无 token。 | 新增 `tests/test_tool_broker.py` |
| P0 | `src/ltam/shared/runtime/ltam_service.py` | 占位 | 实现统一 `decide()`/`authorize_action()` 入口，串联 TokenLineageManager、HybridDecisionEngine、ReceiptManager、graph update。 | 新增 `tests/test_ltam_service.py` |
| P0 | `src/ltam/shared/runtime/storage.py` | 占位 | 实现 versioned sealed-state simulation：graph snapshot、receipt log、revocation list、pattern update metadata。 | 新增 `tests/test_runtime_storage.py` |
| P0 | `src/ltam/shared/runtime/attestation.py` | 占位 | 实现 mock quote、measurement、policy version、repository update verification。 | 新增 `tests/test_attestation.py` |
| P0 | `src/ltam/innovation_1_personal_authorization_graph/graph_update.py` | 占位 | 实现 receipt-admissible update：verify receipt -> update edge weights -> increment graph version。 | 扩展 `tests/test_graph_update.py` |
| P0 | `src/ltam/innovation_1_personal_authorization_graph/graph_schema.py` | 最小权重 | EdgeWeight v2：confirm/reject/revoke/incident/time_decay/stability/risk/confidence。 | 扩展 `tests/test_authorization_graph.py` |
| P0 | `src/ltam/innovation_2_hybrid_enforcement/schemas.py` | 有 DecisionReceipt | 增加 `responsible_edges`、`responsible_subgraph_hash`、`graph_snapshot_id`，并定义 verify payload。 | 扩展 `tests/test_hybrid_schemas.py` |
| P0 | `src/ltam/innovation_2_hybrid_enforcement/decision_engine.py` | 可运行 | 风险分数贡献可解释化，支持 threshold sweep 输出；确保 ALLOW finding 不能覆盖 DENY。 | 扩展 `tests/test_ltam_decision_engine.py` |
| P0 | `src/ltam/innovation_2_hybrid_enforcement/privilege_laundering_detector.py` | 基础规则 | 显式输出 no-permission-union、on-behalf-of mismatch、low-to-high transition 的 responsible edge。 | 扩展 `tests/test_privilege_laundering_detector.py` |
| P0 | `scripts/evaluate_hybrid_enforcement.py` | 已有评估 | 加入 baseline mode：static-only、token-only/AIP-style、AuthGraph-style、PACT-style、SEAgent-style。 | 扩展 `tests/test_evaluate_hybrid_enforcement.py` |

### 8.2 Artifact 加分项 backlog

| 优先级 | 文件 | 任务 | 测试/产物 |
|---|---|---|---|
| P1 | `src/ltam/innovation_2_hybrid_enforcement/responsible_subgraph.py` | 新增责任子图抽取器。 | `tests/test_responsible_subgraph.py` |
| P1 | `src/ltam/innovation_1_personal_authorization_graph/downgrade.py` | 将 responsible edge 与 branch-level downgrade 打通。 | `tests/test_downgrade.py` |
| P1 | `src/ltam/adapters/*` | 统一 adapter token verification contract。 | `tests/test_external_adapters.py` |
| P1 | `src/ltam/baselines/` | 新增 style baselines 的共同接口，避免把 baseline 逻辑塞进 evaluation script。 | `tests/test_baselines.py` |
| P2 | `src/ltam/innovation_3_federated_attack_patterns/risk_pattern.py` | 实现 summary schema、privacy exclusion validator。 | `tests/test_risk_pattern.py` |
| P2 | `pattern_repository.py` | 实现 dedup/min-support/risk rating。 | `tests/test_pattern_repository.py` |
| P2 | `pattern_update.py` | 签名更新包、版本/rollback 检查。 | `tests/test_pattern_update.py` |
| P2 | `pattern_matcher.py` | client-side similarity matching。 | `tests/test_pattern_matcher.py` |

### 8.3 当前代码基础可在论文中如实表述

- 可以说：本地 Python prototype 已实现 token lineage、receipt signing、minimal authorization graph、user preference overlay、hybrid static/dynamic decision engine，并通过 79 个单元测试。
- 可以说：已在 A2ASecBench traces 上生成 19120 个 ActionToken 和 19120 个 ExecutionReceipt，验签错误为 0。
- 可以说：当前离线裁决在四个数据源上能输出软阻断率、硬阻断率、正常确认率、延迟。
- 不能说：完整 Tool Broker mediation 已实现。
- 不能说：真实 SGX enclave / remote attestation / sealed storage 已实现。
- 不能说：federated repository 已实现。

## 9. 实验强化方案

### 9.1 实验矩阵

| 实验 | 支撑 novelty | 支撑 soundness | 支撑 practical deployment | 专门打的 baseline |
|---|---|---|---|---|
| E1 Cross-Agent Laundering Blocking | 证明问题是 chain-level，不是 single-call。 | ASR、pre-execution block、side-effect prevention。 | 展示真实 workflow 中阻断。 | prompt guard、tool-call guard、static-only、SEAgent-style、PACT-style、AuthGraph-style |
| E2 Receipt-Admissible Graph Integrity | 证明 SGX/receipt 不是装饰。 | 伪造/重放/删除/乱序 receipt 被拒。 | ordinary logs vs receipt-backed state。 | no-receipts、no-SGX、ordinary log |
| E3 Personalization Utility | 证明 personalized graph 不是 user history cache。 | cold/warm/post-revoke FPR、confirmation/task。 | benign utility。 | static-only、no-personalization、generic graph |
| E4 Authority Transition Semantics | 证明 no-permission-union/on-behalf-of 能抓住单步合法全链越权。 | responsible edge F1。 | 可解释反馈。 | SEAgent-style MAC、PACT-style argument provenance |
| E5 Current Graph vs Persistent Graph | 直接打 AuthGraph collision。 | 当前 execution graph vs persistent personalized graph。 | 长期用户 workflow。 | AuthGraph-style |
| E6 Token-only vs Graph Enforcement | 直接打 AIP collision。 | token lineage 能保证授权传递，但不能学历史 drift。 | MCP/A2A 风格 delegation。 | AIP-style token-only |
| E7 Federated Pattern Reuse | 若实现，证明不是 CTI sharing。 | variant detection、poison rejection、privacy leakage。 | 跨客户端收益。 | no-fed、exact blacklist |
| E8 Overhead and TCB | 证明系统可部署。 | P50/P95/P99、sealed-state size、graph size、EPC/memory。 | interactive workflow overhead。 | non-SGX broker、LTAM-no-graph |

### 9.2 必须加入的 ablations

- `LTAM-full`
- `LTAM-static-only`
- `LTAM-token-only/AIP-style`
- `LTAM-current-graph/AuthGraph-style`
- `LTAM-argument-provenance/PACT-style`
- `LTAM-MAC/SEAgent-style`
- `LTAM-no-receipts`
- `LTAM-no-feedback`
- `LTAM-no-personalization`
- `LTAM-no-responsible-subgraph`
- `LTAM-no-fed`
- `LTAM-no-SGX/sealed-state`

### 9.3 必须补的安全实验

| 实验 | 设计 | 指标 |
|---|---|---|
| Broker bypass | agent 直接调用 adapter/tool，不带 token。 | bypass rejection rate。 |
| Malicious canonicalization | Broker 把 private 标成 public、external 标成 local、send 标成 read。 | canonicalization tamper detection rate。 |
| External tool token verification | 缺 token、错 tool、过期 token、错 canonical hash。 | adapter rejection rate。 |
| Receipt integrity | forged receipt、replayed receipt、dropped denied receipt、reordered receipt。 | invalid update rejection rate。 |
| Mistaken approval recovery | 用户误确认攻击链，随后 revoke。 | recovery steps、post-revoke ASR。 |
| Cold/warm start | 从无历史到稳定路径。 | confirmations/task、FPR、ASR。 |
| Responsible subgraph | 标注每个攻击的 responsible edge。 | precision、recall、F1、compactness。 |
| Federated poisoning | 恶意客户端提交 fake pattern。 | poisoned rejection、false positive impact。 |
| Privacy leakage | summary schema 中 quasi-identifier 检查。 | raw field leakage count、uniqueness risk。 |

### 9.4 现有报告的使用方式

`hybrid_enforcement_full_eval_summary.md` 可作为 early prototype 证据，但不能直接作为最终 evaluation。它显示当前软阻断率很高、硬误拦率很低，但正常确认率极高，尤其 AgentLAB 正常确认率 99.91%。这说明系统目前安全偏保守，personalized graph utility 还没有被充分证明。

最终论文必须分离：

- security blocking：攻击硬阻断率和软干预率分开；
- benign utility：任务完成率、误硬阻断率、确认次数；
- personalization：随历史增长确认次数是否下降；
- novelty delta：每个最近邻 baseline 失败在哪类 chain-level attack。

## 10. Related Work 定位句

### LLM agent runtime enforcement

LLM agent runtime enforcement 工作展示了在工具调用边界执行策略的重要性，尤其是对 prompt injection、tool misuse 和 unsafe tool invocation 的拦截。本文不声称替代这些运行时防御，而是把防御单位从单次 tool intent 扩展为带 delegation lineage 的 side-effecting action chain，并要求裁决由 trusted runtime 而不是 LLM 产生。

### Provenance and authorization alignment

AuthGraph-style 工作已经说明 provenance graph 与 authorization graph 的 alignment 是 LLM agent 安全的强方向。本文的边界应表述为：我们不 claim graph alignment 本身新颖，而是 claim receipt-admissible、persistent、per-user authorization state 以及 pre-execution chain-level enforcement。

### Argument-level provenance / taint

PACT 和 NeuroTaint 等工作强调 authority-bearing argument provenance 和 LLM-agent information flow，这能捕捉很多参数污染和数据影响路径。LTAM 的补充点是 authority transition：即使单个参数可追踪，peer agents 的 permission union、on-behalf-of mismatch 和 personalized destination drift 仍需要 chain-level authorization semantics。

### Delegation and capability systems

Quire、Macaroons 和 OAuth token exchange 已经给出 scoped delegation、on-behalf-of 和 actor/subject token exchange 的传统基础。本文不能把这些概念包装成新发明；应强调 LTAM 将这些原则落实到多 Agent side-effecting tool actions，并结合 personalized receipt-backed graph 进行执行前判断。

### Trusted execution environments

SGX/Haven/Ryoan/Graphene-SGX 说明 enclave 可以保护不可信平台上的敏感状态和执行路径。本文的 TEE claim 必须非常窄：LTAM 保护 signing keys、authorization state、receipt admissibility 和 enforcement decision，不保护 LLM 本身，也不覆盖 SGX side channels。

### CTI sharing

MISP/STIX/TAXII 等 CTI sharing 解决跨组织威胁情报结构化交换。LTAM 的 federated pattern reuse 只有在它使用 agent-specific responsible subgraph summary、隐私排除规则和 signed advisory updates 时才有差异；否则应作为未来工作处理。

## 11. 收缩后的最终 Claim 边界

本文不声称解决：

- LLM 推理可信或 LLM intent 完全理解。
- 恶意 OS、SGX side channel、物理攻击、DoS 或硬件失陷。
- 未经 Broker/adapter 接入的外部工具和 raw credential 泄漏。
- 所有 prompt injection。
- 所有多 Agent 安全问题。
- 完全无误报、无确认负担的个性化学习。
- 云端 pattern repository 完全可信。

本文真正可以声称：

- 在受控 agent runtime 中，对 side-effecting tool actions 提供 complete mediation：无 LTAM ActionToken 的动作不能执行。
- 用 LTAM 签名 receipt/decision/feedback 作为授权图唯一可信更新源，普通日志和 agent 自证不能更新授权状态。
- 在执行前检测 chain-level authorization laundering，包括 unauthorized delegation、scope/resource/destination/action drift、permission union、dataflow laundering 和 attribution laundering。
- 用 personalized authorization state 在安全地板之上降低稳定正常路径的确认负担，并通过 negative feedback/revocation precedence 避免学坏。
- 用 responsible subgraph 支撑用户反馈、审计和可选的跨客户端风险模式复用。

最终建议：论文主贡献应收缩为 C1 + C2，C3 作为辅助贡献。若后续无法完成 federated pattern 的 privacy/poisoning 实验，就不要把它放在 contribution bullets 的前三位。真正能让 NDSS reviewer 改观的是：complete mediation 落地、receipt-admissible graph update 落地、最近邻 baseline 对比落地、以及一组“单步合法但全链越权”的攻击能被 LTAM 阻断而 AuthGraph/SEAgent/PACT/AIP-style baseline 不能同时低误报地处理。

