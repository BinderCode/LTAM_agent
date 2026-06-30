# NDSS 创新点强化与实质改进提示词

下面这段提示词可直接复制给 Codex，并要求使用 `research-paper` skill 执行。目标不是写完整论文，而是把当前 LTAM 工作从“SGX + 图 + token 的组合”强化成更像 NDSS systems/security paper 的系统贡献，并给出能落到代码和实验的实质改进方案。

```text
请使用 research-paper skill，执行 “NDSS Innovation Strengthening and Technical Revision”，输出中文改进文档。不要写完整论文，不要生成 abstract / introduction / full paper。

项目目录：
/data/bz/multiagent/LTAM_agent/paper_ndss_ltam_auth_graph

算法与实现目录：
/data/bz/multiagent/LTAM_agent

请读取并综合以下材料：
1. sections/novelty_and_reviewer_audit.md
2. sections/method_blueprint.md
3. sections/experiments_plan.md
4. sections/outline.md
5. sections/related_work.md
6. baselines.json
7. literature_pool.json
8. references.bib
9. /home/bz/.codex/attachments/25c69227-3859-4271-9544-25de7f23981a/pasted-text.txt
10. 算法实现与文档：
    - /data/bz/multiagent/LTAM_agent/docs/实现路线.md
    - /data/bz/multiagent/LTAM_agent/docs/创新点2_混合权限执行实现规划.md
    - /data/bz/multiagent/LTAM_agent/docs/实验设计.md
    - /data/bz/multiagent/LTAM_agent/docs/工程文件职责.md
    - /data/bz/multiagent/LTAM_agent/src/ltam/broker/
    - /data/bz/multiagent/LTAM_agent/src/ltam/innovation_1_personal_authorization_graph/
    - /data/bz/multiagent/LTAM_agent/src/ltam/innovation_2_hybrid_enforcement/
    - /data/bz/multiagent/LTAM_agent/src/ltam/innovation_3_federated_attack_patterns/
    - /data/bz/multiagent/LTAM_agent/src/ltam/shared/runtime/
    - /data/bz/multiagent/LTAM_agent/tests/
    - /data/bz/multiagent/LTAM_agent/data/reports/

任务目标：
我希望判断并强化当前创新点，使其更符合 NDSS 系统安全论文标准。请不要只做“话术包装”，而是同时给出：
1. 更尖锐、更可防守的论文 claim；
2. 和 SEAgent / AuthGraph / PACT / NeuroTaint / AIP / Quire / Macaroons / UNICORN / CTI sharing 的差异化定位；
3. 为了避免被审稿人认为是已有技术组合，必须补上的系统机制；
4. 能映射到现有代码目录的实质改进任务；
5. 能支撑这些 claim 的实验修订方案。

当前核心想法：
SGX-protected LTAM 将 ActionToken lineage、ExecutionReceipt、用户反馈和越权事件沉淀为本地带权 Personal Authorization Graph，并结合静态规则和动态图查询，在真实副作用动作执行前防御 Cross-Agent Privilege Laundering；本地越权子图再抽象成隐私保护风险摘要，用于联邦攻击模式复用。

请严格保留以下论文定位：
- 论文不是 prompt guardrail。
- 论文不是单次 tool-call filter。
- 论文不是“让 LLM 安全”的 SGX 论文。
- 论文核心是防御多 Agent 系统中的 Cross-Agent Privilege Laundering，即“单步合法、全链越权”。
- LLM、agent、插件、网页内容、工具返回、agent-agent message、普通日志都不可信。
- 可信根只在 SGX-protected LTAM 中，包括密钥、ActionToken 签发、ExecutionReceipt 签名、撤销状态、授权图更新和 enforcement decision。
- 所有真实副作用动作必须经过 Tool Broker canonicalization，并由 LTAM 在执行前强制检查。
- SGX 只能保护本地授权状态和决策路径，不能被写成保护 LLM 推理安全。

请以 NDSS 审稿人会质疑的方式反向设计创新点。尤其处理这些风险：
- AuthGraph 已经做 authorization graph / provenance graph alignment。
- SEAgent 已经做 MAC / information-flow enforcement。
- PACT 已经做 argument-level provenance。
- AIP 已经做 verifiable delegation / invocation-bound tokens。
- Quire / Macaroons / OAuth Token Exchange 已经做 delegation / on-behalf-of / scoped capability。
- UNICORN / TaintDroid 已经做 provenance / information-flow / anomaly detection。
- MISP / STIX / TAXII 已经做 CTI sharing。

请把本文的创新点重构为更能防守的系统贡献，优先考虑以下方向，但不要机械照抄：

1. Receipt-Admissible Authorization Graph
   将 Personal Authorization Graph 定义为“只有 LTAM 签名的 ExecutionReceipt / DecisionReceipt / FeedbackReceipt 才能更新”的授权状态，而不是普通 provenance log。
   需要给出图更新不变量、伪代码、攻击者不能伪造/删除/重排图证据的条件。

2. Cross-Agent Authority Transition Semantics
   将 Cross-Agent Privilege Laundering 形式化为 agent chain 中 authority transition 的非法组合，而不是单个工具调用异常。
   必须定义 on-behalf-of、no-permission-union、delegation attenuation、scope drift、resource drift、destination drift、semantic action drift。

3. Complete Mediation for Side-Effecting Agent Actions
   明确 Tool Broker / External Tool adapter / LTAM 的强制边界。
   给出“所有真实副作用动作必须携带 LTAM ActionToken”的系统不变量。
   指出如果 agent 绕过 broker、broker 恶意 canonicalize、工具不验 token，系统分别如何失败或如何检测。

4. Hybrid Static-Dynamic Enforcement with Personalized Normality
   说明静态规则是不可绕过 safety floor，动态图不是普通 anomaly detector，而是基于用户真实授权历史的 personalized authorization state。
   必须区分 static-only 能挡住的攻击、AuthGraph/PACT 能挡住的攻击，以及只有 LTAM 通过历史路径和链路漂移才能挡住的攻击。

5. Responsible Edge / Responsible Subgraph Certificate
   不只输出 allow/deny，还输出导致裁决的最小责任边或责任子图。
   这个机制应支撑解释、审计、用户反馈回流和联邦摘要生成。

6. Privacy-Preserving Escalation Pattern Reuse
   联邦部分不能只是 CTI sharing。必须定义 agent-specific escalation pattern schema、隐私排除规则、pattern signing、poisoning mitigation、client-side matching。
   如果该部分风险太大，请建议是否降级为 secondary contribution 或 future extension。

请输出并写入：
sections/ndss_innovation_strengthening_plan.md

输出必须是中文文档，结构如下：

## 1. 总体判断
判断当前 idea 能否通过 NDSS，给出：
- 当前最危险的审稿质疑
- 可以强化成 NDSS 贡献的核心点
- 应该收缩或放弃的 claim

## 2. 重新包装后的一句话 Thesis
给出 3 个版本：
- 强攻击性版本
- 稳健保守版本
- 最推荐版本

每个版本必须避免泛泛而谈，必须点出“chain-level authorization laundering”和“trusted runtime enforcement”。

## 3. 三个可防守的贡献点
把创新点重新组织成 3 个 NDSS-style contributions。每个贡献点包含：
- 贡献名称
- 要解决的系统安全问题
- 为什么已有工作没有完全解决
- 本文的机制是什么
- 需要用哪个实验证明
- 对应代码目录或需要新增的文件

## 4. 不是简单组合的论证
分别回答：
- 为什么不是 SGX + provenance log
- 为什么不是 MAC + graph anomaly detection
- 为什么不是 tool-call guard + user history
- 为什么不是 CTI sharing + agent traces

每一项都必须给出“如果不补机制就会被拒”的警告，以及“补什么机制后才站得住”的修改建议。

## 5. 必须补强的系统机制
按 P0 / P1 / P2 给出实质改进。

P0 必须至少包括：
- complete mediation invariant
- minimal SGX TCB boundary
- broker canonicalization verification
- exact ActionToken binding
- ExecutionReceipt / DecisionReceipt / FeedbackReceipt admissibility
- no-permission-union / on-behalf-of formal semantics
- cold-start and mistaken-user-approval recovery
- risk score calibration or sensitivity analysis
- AuthGraph / SEAgent / PACT / AIP fair comparison

每个改进项必须包含：
- 为什么是审稿风险
- 论文中如何写
- 系统中如何实现
- 实验中如何证明
- 对应文件路径或建议新增文件

## 6. 建议新增或重命名的核心抽象
请给出更有论文辨识度但不过度营销的抽象名，例如：
- Receipt-Admissible Authorization Graph
- Authority Transition Graph
- Laundering-Critical Edge
- Delegation-Bound ActionToken
- Execution-Backed Feedback Update

每个抽象需要说明：
- 定义
- 输入/输出
- 安全性质
- 与现有模块的映射
- 避免和已有工作冲突的表述边界

## 7. 方法部分重构建议
重写 Method 的章节结构，但不要写完整正文。必须包含：
- System and Threat Model
- Design Goals
- Authority Transition Semantics
- LTAM Trusted Runtime
- Receipt-Admissible Graph Update
- Hybrid Enforcement Algorithm
- Responsible Subgraph Extraction
- Federated Pattern Reuse
- Security Properties and Limitations

每节说明：
- 这一节要证明什么
- 要给出哪些定义/算法/图
- 哪些内容不能过度声称

## 8. 代码级改进路线
基于 /data/bz/multiagent/LTAM_agent/src/ltam 和 tests，给出文件级 backlog。
要求：
- 优先复用现有模块，不要凭空设计完全新系统。
- 每个任务要写清楚应修改/新增哪个文件。
- 每个任务要配对应测试。
- 明确哪些是论文必须完成，哪些是 artifact 加分项。

重点检查并规划：
- src/ltam/broker/tool_broker.py
- src/ltam/broker/canonical_action.py
- src/ltam/shared/runtime/ltam_service.py
- src/ltam/shared/runtime/attestation.py
- src/ltam/innovation_1_personal_authorization_graph/actiontoken/
- src/ltam/innovation_1_personal_authorization_graph/trusted_trace_store.py
- src/ltam/innovation_1_personal_authorization_graph/authorization_graph.py
- src/ltam/innovation_2_hybrid_enforcement/decision_engine.py
- src/ltam/innovation_2_hybrid_enforcement/privilege_laundering_detector.py
- src/ltam/innovation_2_hybrid_enforcement/drift_detector.py
- src/ltam/innovation_3_federated_attack_patterns/

## 9. 实验强化方案
基于 experiments_plan.md，重新给出 NDSS 风格实验矩阵。
必须明确：
- 哪些实验支撑 novelty
- 哪些实验支撑 soundness
- 哪些实验支撑 practical deployment
- 哪些实验专门打最近邻 baseline

必须包括：
- static-only vs LTAM full
- token-only / AIP-style vs LTAM full
- AuthGraph-style current execution graph vs LTAM persistent personalized graph
- PACT-style argument provenance vs LTAM chain-level authority transition
- SEAgent-style MAC vs LTAM personalized graph enforcement
- no receipt integrity / no feedback / no federated pattern / no responsible subgraph ablations
- broker bypass tests
- malicious broker canonicalization tests
- external tool token verification tests
- cold start / warm start / mistaken approval / revocation recovery
- federated pattern poisoning and privacy leakage tests
- SGX enclave latency, sealed-state size, EPC/memory pressure

## 10. Related Work 定位句
不要重写 Related Work，只给每类工作 2-3 句 positioning language。
要求：
- 不贬低已有工作
- 明确已有工作解决了什么
- 明确本文只 claim 它们没有覆盖的闭环
- 不要把当前工作说成已有论文

类别至少包括：
- LLM agent runtime enforcement
- provenance and authorization alignment
- argument-level provenance / taint
- delegation and capability systems
- trusted execution environments
- CTI sharing

## 11. 收缩后的最终 Claim 边界
明确本文不声称解决：
- LLM 推理可信
- 恶意 OS / SGX side-channel 的完整防御
- 未经 broker 接入的外部工具
- 所有 prompt injection
- 所有多 agent 安全问题
- 完全无误报的个性化学习

同时明确本文真正声称：
- 在受控 agent runtime 中，对 side-effecting tool actions 提供 complete mediation；
- 用 LTAM 签名 receipt 作为授权图唯一可信更新源；
- 在执行前检测 chain-level privilege laundering；
- 用 responsible subgraph 支撑用户反馈和跨客户端模式复用。

写作约束：
- 中文输出。
- 不要写完整论文正文。
- 不要生成 abstract / introduction / full paper。
- 不要为了鼓励而降低批判强度。
- 不要编造引用；所有引用必须来自 references.bib。若需要新增文献，放入 “待补充引用” 列表并说明需要联网核查。
- 不要把“SGX-Protected Personalized Authorization Graphs for Cross-Agent Privilege Laundering Defense” 当作已有论文。
- 优先给可执行的系统改进，而不是宣传性包装。
- 结论必须直接说明：按当前实现，哪些点已经有代码基础，哪些点还只是论文设想，哪些点不补会被 NDSS 拒。
```

