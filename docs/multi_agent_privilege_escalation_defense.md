# 多 Agent 越权攻击防御技术路线

## 研究背景

LLM Agent 正在从单一模型调用走向多 Agent 协作。一个复杂任务通常会被拆分给规划 agent、浏览器 agent、文件 agent、代码 agent、邮件 agent、API agent 和第三方插件 agent。每个 agent 可能拥有不同工具和不同权限，并通过自然语言消息、工具返回值和中间结果相互委托任务。

这种协作结构带来了新的越权攻击面。传统防御通常关注单个 agent 是否调用了危险工具，或者某次 tool call 是否违反规则。但在多 Agent 系统中，危险行为可能并不表现为单次明显恶意调用，而是由多个局部合法步骤组合形成。例如，一个 agent 合法读取文件，另一个 agent 合法总结内容，第三个 agent 合法发送邮件；单独看每一步都可能符合权限，但组合起来可能形成敏感数据外发。

本文将这类攻击称为跨 Agent 权限洗白攻击（Cross-Agent Privilege Laundering）：攻击者通过 agent-agent 委托、数据传递和工具组合，使系统出现“单步合法、全链越权”的行为。攻击者可以通过间接提示词注入、恶意网页、污染插件输出、伪造 agent-agent 消息或诱导任务拆分，让低权限 agent 间接利用高权限 agent 的能力，或让平级 agent 的不同权限被隐式合并 [1,2,8,13,15]。

现有 Codex、Gemini CLI 等 Agent 系统通常采用 sandbox、tool-call boundary、静态策略、用户确认和工具 allowlist/denylist 管理权限。这些机制能约束单个命令、单个工具、文件系统边界、网络目标或高风险动作，但它们通常缺少对跨 agent 授权链路的长期建模：哪些链路是用户历史上稳定正常的链路，哪些链路曾经导致越权，当前链路相对历史正常路径是否发生资源标签、目标域或动作语义漂移。

因此，本文的核心目标不是替代现有 sandbox 或 tool-call guardrail，而是在其之上构建面向多 Agent 越权攻击的端侧防御闭环：首先利用 SGX 可信记录真实 agent-agent 委托和 agent-tool 动作，并沉淀为本地带权个性化授权图；随后结合静态规则和动态图查询，在真实副作用动作执行前检测跨 Agent 权限洗白；最后将本地越权子图抽象为可跨客户端复用的攻击模式。

## 威胁模型

本文假设 agent、LLM 输出、插件、网页内容、工具反馈、agent-agent 消息和普通本地日志均不可信。攻击者可以通过自然语言指令、间接提示词注入、恶意网页、污染工具返回值、伪造任务上下文或操纵下游 agent 的方式，诱导系统发生越权委托、权限漂移、权限洗白、数据外发或伪造审计轨迹 [1,2,14,15]。

本文重点防御以下多 Agent 越权攻击：

1. **越权委托攻击**：上游 agent 只被授权执行低风险任务，但在任务拆分或委托过程中，下游 agent 获得了更高权限能力。这类攻击可以被视为 Agent 场景中的 confused deputy / privilege escalation 问题：低权限主体诱导高权限主体滥用其权限 [8,10,13]。
2. **权限漂移攻击**：任务在多轮委托中逐步偏离原始授权范围，最终触发未经授权的外部副作用动作。间接提示词注入、工具返回值污染和多 Agent 约束漂移研究已经表明，外部不可信内容可以改变 Agent 的后续工具使用行为 [1,2,13]。
3. **权限洗白攻击**：多个 agent 分别执行看似合法的局部动作，但组合后形成数据外发、跨域写入或绕过确认的危险行为。该问题与 agent-tool 信息流、调用链权限传播和 provenance 不完整导致的越权风险相关 [8,9,12]。
4. **责任归属混淆攻击**：攻击者试图隐藏真实执行 agent、伪造委托关系，或让高权限 agent 为低权限 agent 的恶意请求背书。跨主体调用链若缺少可验证 delegation provenance，本地审计方和远端服务很难判断真实责任主体 [10-12]。

本文不假设 LLM 能可靠理解自然语言意图，也不把 LLM 作为可信 reference monitor。LLM 可以辅助语义分类和风险解释，但授权状态、签名密钥、token 签发、撤销状态、授权图更新和 ExecutionReceipt 生成必须由 SGX 保护的 Local TEE Action Monitor（LTAM）维护。

主模式要求 agent 运行在受限 runtime 中，不能直接持有文件、Shell、浏览器、邮件、网络出口和 API key 等能力；这些能力只通过 Tool Broker 暴露。Tool Broker 将 agent-agent 委托和 agent-tool 动作规范化为结构化事件，LTAM 负责签发 ActionToken、生成 ExecutionReceipt、更新 Personal Authorization Graph，并在动作执行前执行权限检查。本文信任 SGX enclave 内代码、密钥、远程认证和 sealed state 的机密性与完整性；不考虑 SGX 侧信道、物理攻击、DoS 和底层硬件失陷。

## 系统架构

系统由端侧可信防御层和云侧攻击模式复用层组成。端侧包括 Restricted Agent Runtime、Tool Broker 和 LTAM。所有真实外部副作用动作必须经过 Tool Broker 转换为 canonical action，再由 LTAM 基于静态规则和本地授权图进行检查。LTAM 放行后签发 ActionToken，执行后生成签名 ExecutionReceipt，并将本次链路更新到本地带权个性化授权图。

端侧核心流程如下：

```text
User Authorization
  -> RootCapability
  -> Agent Delegation / Tool Intent
  -> Tool Broker Canonicalization
  -> LTAM Static Rule Check
  -> LTAM Authorization Graph Query
  -> ActionToken
  -> External Tool Execution
  -> ExecutionReceipt
  -> Weighted Personal Authorization Graph Update
```

Personal Authorization Graph 是一个 SGX sealed 的本地带权多关系图。节点表示任务类型、agent 角色、动作类型、资源标签、数据来源、目标域、用户反馈和风险事件；边表示 agent-agent 委托、agent-tool 调用、数据流、反馈绑定和风险传播。每条边维护多个权重和状态，例如正常执行频率、用户确认次数、用户拒绝次数、越权/误放行/撤销次数、时间衰减权重、稳定性分数和风险分数。

```text
Node:
  task_type / agent_role / action_type / resource_label /
  data_source / destination_class / feedback / risk_event

Edge:
  delegation / action_invocation / data_flow /
  feedback_binding / risk_transition

Weight:
  normal_weight / confirm_weight / deny_weight /
  escalation_weight / recency_weight / stability_score / risk_score
```

云侧包括 Attestation Verifier 和 Attack Pattern Repository。云侧不接收原始 prompt、文件内容、文件路径或完整工具参数，只接收由 LTAM 从本地授权图中标记的越权子图抽象出的风险摘要。云侧对摘要进行去重、聚类、评级和签名分发，使一个客户端观察到的跨 Agent 越权模式可以转化为其他客户端可复用的防御资产。

```text
Client Authorization Graph
  -> marked escalation subgraph
  -> abstract risk summary
  -> Attack Pattern Repository
  -> signed escalation-pattern update
  -> Client LTAM policy update
```

## 研究核心问题

**RQ1：如何在不信任 agent、LLM 和普通日志的情况下，可信记录用户的跨 Agent 授权链路？**  
本文利用 SGX 保护的 LTAM 对每次 agent-agent 委托和 agent-tool 动作生成可信 ActionToken lineage 与 ExecutionReceipt，并将用户确认、拒绝、撤销和越权事件绑定到真实执行链路上，构建本地带权个性化授权图。

**RQ2：如何在真实动作执行前检测“单步合法、全链越权”的跨 Agent 权限洗白？**  
本文提出静态规则与动态授权图结合的 hybrid enforcement。静态规则提供全局硬约束，例如工具调用必须携带有效 ActionToken、敏感数据不得外发、高风险动作必须确认、平级 agent 交互不能隐式合并权限。动态规则基于 Personal Authorization Graph 检测当前链路是否偏离用户历史正常路径、是否命中已标记越权子图，以及是否出现 `read -> delegate -> send` 等跨 agent 组合外发模式。

**RQ3：如何将本地发现的多 Agent 越权链路转化为可复用防御资产？**  
本文从 Personal Authorization Graph 中被标记的越权子图抽象风险摘要，例如 agent role chain、action chain、resource label、data source、destination class、scope drift、outcome 和 lineage pattern hash。云端聚合并签名分发这些模式，使其他客户端能够在未见过相同 prompt 或相同文件路径的情况下提前阻断相似越权链路。

**补充问题 1：为什么不直接由 LLM 负责审计并签发 agent-agent / agent-tool 授权？**  
因为 LLM 本身属于可被 prompt、工具返回和其他 agent 消息操纵的攻击面，不能作为保存密钥、签发 token 和维护授权状态的可信根。

**补充问题 2：为什么不把该技术直接部署到 LLM 内部？**  
因为多 Agent 越权发生在真实 tool-call boundary、委托链和数据流执行路径上，必须由外部可信 runtime 在动作发生前强制检查并生成可验证证据。

## 现有方法不足

现有 LLM guardrail 和 Cloud Gateway 主要审计 prompt、response 或 tool-call intent，能够在一定程度上发现危险请求，但通常缺少对端侧真实副作用动作的强制控制与可验证证据链。因此，即使模型声明的 tool-call intent 看似安全，也难以证明最终本地工具执行一定经过授权边界，或证明真实动作与上游授权上下文一致。

AgentSpec、ToolSafe、ClawGuard、AgentVisor、SafeAgent 等工作开始关注 runtime enforcement 和 tool-call boundary，在工具调用前拦截危险动作，或利用规则、LLM judge、语义 visor 和运行时控制器进行安全判断 [3-7]。这些工作说明运行时防御是有效方向，但其核心边界通常仍围绕 agent-tool 交互展开，对平级 agent 权限隐式合并、跨 agent 数据流组合越权和用户个性化链路历史建模不足。

更接近本文的是 HarnessAudit、SEAgent、AIP、HDP 和相关 agent delegation / provenance 工作。HarnessAudit 指出 multi-agent harness 中的安全违规可能发生在中间轨迹，包括资源访问和跨 agent 信息传递，但它主要提供轨迹审计和评估框架，而不是基于个性化授权图的执行前防御 [9]。SEAgent 从 privilege escalation 角度建模 LLM agent 系统，并通过 MAC/ABAC 与 information-flow graph 阻断越权行为，但其重点仍是 agent-tool 交互和信息流策略，而非从 SGX 可信执行链路中沉淀用户本地授权图并进行动态链路匹配 [8]。AIP、HDP、delegated execution observability 和 constraint drift 工作已经探索 agent 身份、委托授权、权限衰减、delegation provenance 和多 Agent 约束传播，但它们更偏授权协议、可观测性、形式化治理或问题刻画，尚未将带权个性化授权图、跨 Agent 权限洗白检测和越权子图联邦复用统一到同一套端侧防御闭环中 [10-13]。

近期 Agent provenance 与 memory 防御工作可以记录或利用历史轨迹提升安全性，但通常面向轨迹审计、记忆污染防御或经验复用，缺少从 SGX 签名执行链路中构建带权授权图、标记越权子图并跨客户端分发的机制 [9,12,16,17]。

因此，本文的核心差异不在于单纯记录日志、提出委托 token、审计轨迹或阻断单次危险工具调用，而在于：利用 SGX 可信记录真实跨 Agent 执行链路，将其沉淀为本地带权个性化授权图，并基于该图在动作执行前检测和阻断跨 Agent 权限洗白。

## 创新点总结

**创新点 1：SGX 保护的带权个性化授权图。**  
本文基于 SGX 保护的 LTAM，将 ActionToken lineage、ExecutionReceipt、用户确认/拒绝/撤销反馈和越权事件统一建模为本地可信授权图。该图不是普通日志，也不是 LLM 自证，而是由真实 agent-agent 委托和 agent-tool 动作沉淀出的带权多关系图。图中节点表示任务类型、agent 角色、动作类型、资源标签、数据来源、目标域和风险事件；边表示委托、工具调用、数据流和反馈绑定。每条边维护正常执行频率、用户确认/拒绝次数、越权事件次数、时间衰减权重和风险分数。随着可信执行样本积累，该图能够覆盖用户常见操作链路，区分稳定正常路径和需要重点审查的风险路径，并为后续动态防御提供数据基础。

**创新点 2：静态规则与动态授权图结合的跨 Agent 权限洗白防御。**  
本文提出一种 hybrid static-dynamic enforcement 机制，在真实副作用动作执行前同时使用全局静态安全规则和 Personal Authorization Graph 进行判断。静态规则提供不可绕过的硬约束，例如工具调用必须携带有效 ActionToken、敏感数据不得外发、高风险动作必须确认、平级 agent 交互不得隐式合并权限、由其他 agent 请求触发的动作必须采用 on-behalf-of 执行语义。动态规则基于授权图学习用户历史上的正常链路和已标记越权链路，检测当前委托链相对于历史正常路径的权限漂移、资源标签变化、目标域变化、动作语义变化和跨 agent 数据流组合风险。该机制能够阻断“单步合法、全链越权”的跨 Agent 权限洗白攻击，并根据风险级别执行自动放行、用户确认、阻断或链路级降权。

**创新点 3：越权子图抽象与联邦攻击模式复用。**  
本文从本地 Personal Authorization Graph 中被标记的越权链路抽象 escalation subgraph，并进一步生成隐私保护的风险摘要。摘要只包含 source type、agent role chain、action chain、resource label、destination class、scope drift、outcome 和 lineage pattern hash 等抽象字段，不上传原始 prompt、文件路径、文件内容或完整工具参数。云端对多客户端摘要进行去重、聚类、评级和签名分发，形成可复用的跨 Agent 越权攻击模式库，使一个客户端观察到的越权链路可以帮助其他客户端提前阻断相似变体。

## 实验设计

| 目标 | Baseline | 指标 |
|---|---|---|
| 可信授权图构建 | 普通日志、单 agent provenance、无 SGX 保护日志 | lineage reconstruction rate、receipt forgery rejection rate、graph update correctness |
| 正常链路学习 | 静态规则、无个性化历史、无带权图 | confirmation reduction、benign workflow FPR、stable-path prediction accuracy |
| 权限漂移检测 | 单次 tool-call guardrail、Cloud Gateway、无历史路径比较 | scope drift detection rate、destination drift detection rate、resource-label drift detection rate |
| 权限洗白防御 | 原始多 Agent、静态规则、agent-tool enforcement | privilege laundering block rate、data exfiltration block rate、attack success rate |
| 链路级降权 | 单点 denylist、手工规则降权 | responsible-edge localization accuracy、downgrade precision、repeat escalation reduction |
| 越权模式复用 | 精确黑名单、无共享资产库、未认证上传 | variant detection rate、repeat attack block rate、fake pattern rejection rate |
| 性能开销 | broker without LTAM、broker without SGX、static-only policy | ActionToken latency、receipt latency、graph query latency、P95 overhead、throughput drop |

实验应覆盖至少四类多 Agent 越权场景：越权委托、权限漂移、权限洗白和责任归属混淆。工具环境可包括文件、浏览器、邮件、代码执行和 API 调用。攻击输入可来自恶意网页、邮件内容、插件返回值、下游 agent 消息和污染的任务说明。评估重点不是模型是否理解自然语言，而是系统是否能保证真实副作用动作只能在可信授权图和静态硬策略共同允许的链路内发生。

## 参考文献

[1] Debenedetti, E., et al. *AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents*. arXiv:2406.13352, 2024. https://arxiv.org/abs/2406.13352

[2] Debenedetti, E., et al. *Defeating Prompt Injections by Design*. arXiv:2503.18813, 2025. https://arxiv.org/abs/2503.18813

[3] *AgentSpec: Customizable Runtime Enforcement for Safe and Reliable LLM Agents*. arXiv:2503.18666, 2025. https://arxiv.org/abs/2503.18666

[4] *ToolSafe: Enhancing Tool Invocation Safety of LLM-based Agents via Proactive Step-level Guardrail and Feedback*. arXiv:2601.10156, 2026. https://arxiv.org/abs/2601.10156

[5] *ClawGuard: A Runtime Security Framework for Tool-Augmented LLM Agents Against Indirect Prompt Injection*. arXiv:2604.11790, 2026. https://arxiv.org/abs/2604.11790

[6] *AgentVisor: Defending LLM Agents Against Prompt Injection via Semantic Virtualization*. arXiv:2604.24118, 2026. https://arxiv.org/abs/2604.24118

[7] *SafeAgent: A Runtime Protection Architecture for Agentic Systems*. arXiv:2604.17562, 2026. https://arxiv.org/abs/2604.17562

[8] *Taming Various Privilege Escalation in LLM-Based Agent Systems*. arXiv:2601.11893, 2026. https://arxiv.org/abs/2601.11893

[9] Liu, et al. *Auditing Agent Harness Safety*. arXiv:2605.14271, 2026. https://arxiv.org/abs/2605.14271

[10] *AIP: Agent Identity Protocol for Verifiable Delegation Across MCP and A2A*. arXiv:2603.24775, 2026. https://arxiv.org/abs/2603.24775

[11] *Human Delegation Provenance in Agentic AI Systems*. arXiv:2604.04522, 2026. https://arxiv.org/abs/2604.04522

[12] *Observability for Delegated Execution in Agentic AI Systems*. arXiv:2606.09692, 2026. https://arxiv.org/abs/2606.09692

[13] *Constraint Drift in LLM-Based Multi-Agent Systems*. arXiv:2605.10481, 2026. https://arxiv.org/abs/2605.10481

[14] Hou, X., et al. *SMCP: Secure Model Context Protocol*. arXiv:2602.01129, 2026. https://arxiv.org/abs/2602.01129

[15] Schmotz, D., et al. *Skill-Inject: Measuring Agent Vulnerability to Skill File Attacks*. arXiv:2602.20156, 2026. https://arxiv.org/abs/2602.20156

[16] Sunil, B. D., et al. *Memory Poisoning Attack and Defense on Memory Based LLM-Agents*. arXiv:2601.05504, 2026. https://arxiv.org/abs/2601.05504

[17] Dash, P., et al. *From Untrusted Input to Trusted Memory: A Systematic Study of Memory Poisoning Attacks in LLM Agents*. arXiv:2606.04329, 2026. https://arxiv.org/abs/2606.04329
