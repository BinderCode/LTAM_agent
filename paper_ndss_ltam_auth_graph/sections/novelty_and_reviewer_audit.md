# Novelty and Reviewer Risk Audit

Audit date: 2026-06-12

Scope: This audit checks the current idea and planning artifacts, not a finished paper. It intentionally uses a harsh NDSS systems/security reviewer lens. It does not generate an abstract, introduction, or full paper.

Verified sources used include arXiv API/pages, USENIX pages, NDSS pages, IETF Datatracker/RFC pages, IACR ePrint, OASIS CTI documentation, MISP project/ACM DOI pages, and OSTI.

## 1. Executive Verdict

- Novelty: Moderate
- Technical Soundness: Weak-to-Moderate
- NDSS Fit: Moderate-to-Strong
- Current Risk: High
- Most likely current review outcome: Borderline Reject

The problem is real and timely: multi-agent delegation can create chain-level privilege escalation that is not visible in a single prompt or tool call. However, the current formulation is at high risk of being viewed as a composition of existing ideas unless it sharply proves a new mechanism beyond SEAgent-style MAC, AuthGraph-style authorization/provenance alignment, PACT-style argument provenance, AIP-style delegated capability tokens, and CTI-style pattern sharing.

The strongest defensible delta is not "SGX + graph + tokens." It is:

1. a trusted runtime loop that makes every side-effecting action canonicalized, lineage-bound, tokenized, and receipted before execution;
2. a per-user weighted authorization graph updated from signed receipts and explicit negative feedback;
3. chain-level laundering detection over multi-agent delegation paths;
4. privacy-preserving escalation subgraph sharing.

That delta is promising, but the current plan still has P0 weaknesses: the Tool Broker enforcement invariant is asserted but not proven, the dynamic risk model is underspecified, the SGX trust boundary may be too broad, and the nearest 2026 prior work is dangerously close.

## 2. One-Sentence Paper Claim

LTAM is a trusted runtime reference monitor that converts multi-agent delegation and tool execution into signed, lineage-bound authorization events, learns a per-user weighted authorization graph from those events, and blocks chain-level privilege laundering before side effects occur.

## 3. Closest Prior Work Collision Matrix

| Prior work | What it already solves | What overlaps with our idea | What it does NOT solve | Our defensible delta | Reviewer risk level |
|---|---|---|---|---|---|
| SEAgent [@ji2026seagent] | Formalizes privilege escalation in LLM-agent systems and proposes MAC/information-flow enforcement. | Same threat neighborhood: privilege escalation, confused deputy, untrusted agents, information-flow graph. | Does not provide SGX-sealed per-user weighted history, receipt-backed feedback updates, or federated escalation subgraph reuse. | Position LTAM as personalized, receipt-backed, history-aware enforcement layered above static MAC. | High |
| AuthGraph [@wang2026authgraph] | Builds a clean authorization graph and an execution provenance graph, then aligns them to detect injection-driven deviations. | Very close: authorization graph, provenance graph, tool/parameter-source deviations, AgentDojo/AgentDyn evaluation. | Does not appear to maintain a persistent per-user weighted authorization memory, negative feedback graph, SGX-sealed receipts, or federated pattern sharing. | Must prove that persistent personalized graph and signed execution evidence catch attacks AuthGraph misses or reduce friction. | Critical |
| PACT [@fan2026pact] | Tracks authority-bearing tool arguments and their provenance. | Strong overlap on tool argument roles, provenance, and enforcement before tool execution. | Does not model full multi-agent role chains, per-user normality, federated escalation summaries, or SGX-protected receipt chains. | Use PACT as argument-level baseline and show LTAM catches permission union and role-chain laundering beyond argument taint. | High |
| NeuroTaint [@cai2026neurotaint] | Reframes information-flow tracking for LLM agents where taint propagates through probabilistic natural-language reasoning. | Overlap on LLM-agent data flow and taint-like source influence. | Not a complete authorization-token, receipt, and user-specific enforcement memory. | Emphasize authorization decisions over taint propagation; compare on exfiltration and over-taint. | Medium |
| AgentDojo [@debenedetti2024agentdojo] | Dynamic benchmark for indirect prompt injection attacks and defenses. | Tool-use tasks, side effects, indirect injection. | Benchmark, not a persistent trusted authorization system. | Use as evaluation substrate, not competing method. | Low |
| InjecAgent [@zhan2024injecagent] | Large benchmark for indirect prompt injections in tool-integrated agents. | Exfiltration and direct harm scenarios. | Does not provide enforcement architecture. | Use for attack scenarios. | Low |
| ToolEmu [@ruan2023toolemu] | Emulates risky tool execution and identifies LM-agent failures. | Side-effecting tools and high-risk actions. | Not a runtime reference monitor. | Use for high-stakes tool templates and failure taxonomy. | Low |
| AgentSecBench [@alpay2026agentsecbench] | Measures prompt injection, privacy leakage, and tool-use integrity through security games. | Tool-use integrity, leakage, policy projection. | Does not appear to define SGX-sealed personalized graph learning or federated attack pattern reuse. | Use metrics/security games to sharpen evaluation. | Medium |
| AIP [to add: arXiv:2603.24775] | Verifiable delegation across MCP/A2A with invocation-bound capability tokens. | Very close on agent identity, delegated authorization, token chains, provenance-oriented completion records. | Does not focus on personalized authorization graph learning, SGX-sealed local state, or federated escalation subgraphs. | Must add as baseline/related work; LTAM must be framed as runtime learning/enforcement beyond delegation tokens. | Critical |
| Quire [@dietz2011quire] | Lightweight call-chain provenance and confused-deputy mitigation for smartphone IPC. | On-behalf-of semantics and provenance-bound authority. | Not LLM-agent-specific; no personalized graph learning, semantic tool arguments, or federated reuse. | Use as systems-security foundation; do not overclaim novelty on on-behalf-of. | Medium |
| Macaroons [@birgisson2014macaroons] | Attenuable delegated credentials with contextual caveats. | Scoped capabilities and delegation constraints. | No agent-specific dynamic graph, feedback learning, or receipt-backed laundering detection. | Position ActionToken lineage as system-specific use of scoped authorization, not a new credential primitive. | Medium |
| OAuth Token Exchange [@jones2020tokenexchange] | Standard actor/subject token exchange and delegation semantics. | On-behalf-of delegation. | No LLM-agent enforcement or graph learning. | Use as background; avoid claiming on-behalf-of is novel. | Medium |
| TaintDroid [@enck2010taintdroid] | Runtime data-flow tracking for privacy-sensitive smartphone data. | Data-flow exfiltration tracking. | Does not address semantic agent delegation or authorization lineage. | Compare on why ordinary taint is insufficient for agent authority. | Low |
| UNICORN [@han2020unicorn] | Runtime provenance graph anomaly detection for APTs. | Graph-based long-horizon behavior and anomaly detection. | Not authorization-time enforcement for agent tool actions; no user-specific delegated capability model. | Use as provenance graph precedent; show LTAM differs by pre-execution authorization. | Medium |
| MISP/STIX/TAXII [@wagner2016misp; @oasis2026cti] | Collaborative CTI representation and sharing. | Federated pattern sharing. | Not tailored to agent lineage or privacy-preserving escalation subgraphs. | Treat as CTI background, not as the novelty itself. | Low |
| Cross-Agent Privilege Escalation public reports | Show cross-agent escalation where one agent modifies another agent's configuration. | Directly overlaps with problem framing. | Mostly blog/industry reports, not a complete academic defense. | Cite as motivation if acceptable; do not pretend the attack class is unnamed. | Medium |

## 4. Is This Just a Combination?

Current reviewer risk: yes, it can look like a combination unless the paper proves a stronger systems contribution.

### SGX + provenance log

If LTAM is only "put the log in SGX," the paper is weak. SGX-protected logs are not enough for NDSS. The paper must show that receipts are not merely audit artifacts: they are the only admissible graph update source and the basis for pre-execution enforcement.

Required sharpening:

- Define a formal invariant: graph updates only from signed receipts and feedback events.
- Show attacks where ordinary logs are forged, omitted, or reordered, while receipt chains reject the tampering.
- Keep SGX claims narrow: LTAM protects authorization state and signing, not the LLM.

### MAC + graph anomaly detection

If the dynamic graph is just anomaly detection on top of MAC, novelty is weak against SEAgent and UNICORN. The graph must be an authorization object with explicit user feedback, revocation, and on-behalf-of semantics.

Required sharpening:

- Separate static safety floors from personalized graph evidence.
- Show classes where MAC is too coarse but LTAM catches drift through role/resource/destination path history.
- Report false positives and confirmation reduction, not only ASR.

### Tool-call guard + user history

This is the most dangerous simplification. A reviewer may say LTAM is a tool-call guard with a history cache. To avoid this, the method must make chain-level composition the unit of enforcement.

Required sharpening:

- Define Cross-Agent Privilege Laundering as a property of a path, not an individual call.
- Evaluate permission union and attribution laundering, where no single tool call is enough.
- Measure responsible subgraph localization.

### CTI sharing + agent traces

Federated escalation sharing can look incremental. It becomes defensible only if the summary format is new enough to support agent-lineage matching and private enough to avoid raw prompt/path leakage.

Required sharpening:

- Define exact summary schema and privacy exclusion rules.
- Include poisoning experiments.
- Show variant generalization across clients.

## 5. Technical Vulnerabilities / Hidden Assumptions

| Vulnerability | Severity | Reviewer complaint | How to fix in paper | How to fix in system/evaluation |
|---|---|---|---|---|
| Tool Broker complete mediation is asserted, not proven. | Critical | "Agents may bypass the broker or call tools directly; then LTAM does not matter." | State a precise deployment assumption and required mediation invariant. | Demonstrate tool credentials are unavailable outside Broker; add bypass attempt tests. |
| Tool Broker is partly trusted but not specified. | Major | "You say only LTAM is trusted, but Broker canonicalization is security-critical." | Clarify Broker TCB: either trusted shim, verified adapter, or untrusted normalizer with LTAM validation. | Test malicious Broker canonicalization, argument relabeling, missing lineage. |
| SGX enclave boundary may be too large. | Major | "Graph storage, token signing, policy matching, pattern matching, and maybe graph queries inside SGX may exceed EPC or be slow." | Define minimal enclave boundary and move non-sensitive preprocessing outside. | Report enclave memory, sealed-state size, P95 latency, graph scale. |
| Personal graph can learn user mistakes. | Critical | "If a user once approves a bad chain, the graph normalizes it." | Define negative feedback precedence and safety floors. | Include mistaken-confirmation/revocation recovery experiments. |
| Cold start degenerates to static rules. | Major | "Before history exists, the dynamic method contributes nothing." | Explicitly state cold-start policy and transition to learned mode. | Evaluate cold-start, warm-start, and post-revocation phases separately. |
| Risk score looks hand-tuned. | Critical | "The risk formula is arbitrary and may overfit." | Either formalize as deterministic policy score with interpretable weights or learn/calibrate on held-out data. | Sensitivity analysis for thresholds/weights; report calibration curves. |
| AuthGraph collision. | Critical | "AuthGraph already aligns authorization and provenance graphs." | Put AuthGraph in main related work and baseline matrix. | Reimplement or approximate AuthGraph on same tasks; show delta from persistence/personalization/SGX/federation. |
| AIP collision. | Critical | "AIP already provides verifiable delegation and completion records across MCP/A2A." | Add AIP to related work; narrow ActionToken novelty. | Compare token-chain-only defense vs LTAM graph learning. |
| Federated sharing can leak private info. | Major | "Role chain + resource label + destination class may identify a user/workflow." | Define privacy threat model and k-anonymity/minimum support or enterprise-only sharing. | Add schema leakage audit and membership-inference style tests. |
| Federated pattern repository can be poisoned. | Major | "Attackers can submit fake patterns causing denial of service." | Define attestation, trust tier, minimum independent submissions, rollback. | Evaluate fake pattern rejection and false-positive impact. |
| On-behalf-of semantics underformalized. | Major | "What exactly is effective authority of a chain?" | Define authority join/attenuation rules and no-permission-union invariant. | Include tests for peer capability union and delegation-depth violations. |
| ActionToken may be over-broad. | Major | "Token schema includes action family; that can accidentally authorize variants." | Prefer one canonical action per token unless bounded family is formally defined. | Add replay, scope expansion, and token substitution tests. |
| ExecutionReceipt chain can be incomplete. | Major | "Receipts after execution do not prevent all pre-execution ambiguity." | Require denied, confirmed, downscoped, and skipped attempts to be receipted. | Measure lineage reconstruction with dropped/reordered events. |
| Responsible-edge localization may be unverifiable. | Major | "Explanations may be post-hoc." | Define ground truth labels for custom attacks. | Report responsible edge precision/recall and compactness. |
| External tools must verify token. | Critical | "If tools do not verify ActionTokens, the runtime loop is optional." | Specify tool adapter contract. | Include adapter-level tests that reject missing/wrong/expired tokens. |
| User confirmation burden may be high. | Major | "The system may be secure by asking the user constantly." | Make confirmation reduction a primary claim only if evaluated. | Report confirmations/task and benign completion rate. |
| Privacy vs utility of summaries is underspecified. | Major | "Over-abstracted summaries may not match variants; detailed summaries leak." | Define similarity function and privacy budget. | Plot detection vs false match vs summary granularity. |
| Static rules may do most of the work. | Major | "The personalized graph may add little beyond hard rules." | State which attacks require graph evidence. | Ablate static-only vs full LTAM on path-drift and permission-union attacks. |

## 6. Missing Baselines

Current `baselines.json` is directionally good but missing several strong baselines that a reviewer will expect.

### Runtime enforcement and tool-call policy

Add or verify:

- AgentSpec, arXiv:2503.18666. Verified by arXiv API. Strong runtime enforcement baseline.
- ToolSafe, arXiv:2601.10156. Verified by arXiv API. Step-level guardrail/tool invocation safety.
- ClawGuard, arXiv:2604.11790. Verified by arXiv API. Runtime security against indirect prompt injection.
- AgentVisor, arXiv:2604.24118. Verified by arXiv API. Semantic virtualization defense.
- SafeAgent, arXiv:2604.17562. Verified by arXiv API. Runtime protection architecture.

### Prompt injection by design

Add:

- Defeating Prompt Injections by Design, arXiv:2503.18813. Verified by arXiv API. This is likely a strong baseline or related work for design-level prompt injection defense.

### Agent identity / delegation protocol

Add:

- AIP: Agent Identity Protocol for Verifiable Delegation Across MCP and A2A, arXiv:2603.24775. Verified by arXiv API and web search. This is a critical collision with ActionToken lineage.
- HDP: Human Delegation Provenance in Agentic AI Systems, arXiv:2604.04522. Verified by arXiv API.
- Observability for Delegated Execution in Agentic AI Systems, arXiv:2606.09692. Verified by arXiv API.

### Harness audit / observability

Add:

- Auditing Agent Harness Safety, arXiv:2605.14271. Verified by arXiv API.

### Memory poisoning / persistent control

Add:

- Skill-Inject, arXiv:2602.20156. Verified by arXiv API.
- Memory Poisoning Attack and Defense on Memory Based LLM-Agents, arXiv:2601.05504. Verified by arXiv API.
- From Untrusted Input to Trusted Memory, arXiv:2606.04329. Verified by arXiv API.

### TEE / confidential agentic AI

Add as related work, not necessarily baseline:

- A Survey of Confidential Computing for Agentic AI, arXiv:2605.03213. Found by web search; needs BibTeX verification before inclusion.
- Contextual Agent Authorization Mesh (CAAM), IETF Internet-Draft. Found by web search; needs careful status handling because it is an Internet-Draft, not peer-reviewed.

### Non-academic but close motivation

Add to motivation or footnote only if acceptable:

- Cross-Agent Privilege Escalation: When Agents Free Each Other. Public report/blog, not a peer-reviewed baseline. This is close to the problem framing and should not be ignored.

## 7. Evaluation Weaknesses

### RQ gaps

- RQ1 is good but must separate attacks where static-only already blocks from attacks requiring graph history.
- RQ2 needs a clear benign task suite and utility metric. "Benign workflow utility" is otherwise too soft.
- RQ3 is essential, not optional. Without personalization convergence results, the graph contribution is weak.
- RQ4 is essential because responsible-edge localization supports both explanations and federated summaries.
- RQ5 is risky: federated pattern sharing may be too much for one paper unless implemented and evaluated convincingly.
- RQ6 must include EPC/memory and sealed-state overhead, not just latency.

### Weak metrics

- "Privilege Laundering Block Rate" needs formal denominator: all labeled laundering attempts.
- "Stable-path prediction accuracy" needs ground truth from user approvals or scripted policy.
- "Responsible subgraph F1" requires manually labeled ground truth.
- "Raw Data Exposure = zero" is not enough; need privacy leakage analysis for quasi-identifiers.

### Dataset/scenario risk

- AgentDojo/InjecAgent/ToolEmu are not inherently multi-agent. The conversion to multi-agent workflows must be documented and released.
- Custom A2ASecBench/LTAM traces may be viewed as self-serving unless paired with public benchmark-derived scenarios.
- AgentRedBench and AgentSecBench are very recent; artifact availability must be checked.

### Baseline fairness risks

- SEAgent/AuthGraph/PACT reimplementations may be incomplete. If approximated, label them "style baseline" and be transparent.
- Prompt guard baseline must use a strong prompt-injection defense, not a weak ad hoc LLM judge.
- Static-only LTAM may include too much of the proposed system; good for ablation, not external baseline.

### Missing ablations

- w/o complete mediation or with bypass attempts.
- w/o negative feedback precedence.
- w/o on-behalf-of binding.
- w/o token-action binding.
- w/o receipt-chain integrity.
- w/o graph history but with current execution graph.
- federated pattern poisoning.
- summary granularity privacy/utility tradeoff.

### Results needed for acceptance

The paper will be hard to accept without:

1. AuthGraph/SEAgent/PACT/AIP comparisons or convincingly scoped style baselines.
2. A proof or empirical demonstration that all sensitive tools are mediated.
3. An attack family where prompt guards, tool-call guards, and static MAC all fail but LTAM succeeds.
4. Benign utility and confirmation-burden numbers.
5. Tamper/replay tests showing receipts and SGX matter.
6. Cold-start and post-revocation behavior.

## 8. Reference Verification

### Current references.bib

| bibtex_key | title | verified source URL | status | notes |
|---|---|---|---|---|
| yao2022react | ReAct: Synergizing Reasoning and Acting in Language Models | https://arxiv.org/abs/2210.03629 | verified | arXiv title/authors/year match. |
| wu2023autogen | AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation | https://arxiv.org/abs/2308.08155 | verified | arXiv title/authors/year match. |
| hong2023metagpt | MetaGPT: Meta Programming for A Multi-Agent Collaborative Framework | https://arxiv.org/abs/2308.00352 | verified | arXiv title/authors/year match. |
| li2023camel | CAMEL: Communicative Agents for "Mind" Exploration of Large Language Model Society | https://arxiv.org/abs/2303.17760 | verified | arXiv title/authors/year match. |
| ruan2023toolemu | Identifying the Risks of LM Agents with an LM-Emulated Sandbox | https://arxiv.org/abs/2309.15817 | verified | arXiv title/authors/year match. |
| zhan2024injecagent | InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated Large Language Model Agents | https://arxiv.org/abs/2403.02691 | verified | arXiv title/authors/year match. |
| debenedetti2024agentdojo | AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents | https://arxiv.org/abs/2406.13352 | verified | arXiv title/authors/year match. |
| andriushchenko2024agentharm | AgentHarm: A Benchmark for Measuring Harmfulness of LLM Agents | https://arxiv.org/abs/2410.09024 | verified | arXiv published 2024; BibTeX year 2025 because venue is ICLR 2025. Acceptable but note both. |
| shi2025toolhijacker | Prompt Injection Attack to Tool Selection in LLM Agents | https://arxiv.org/abs/2504.19793 | verified | arXiv title/authors/year match. |
| li2026agentdyn | AgentDyn: Are Your Agent Security Defenses Deployable in Real-World Dynamic Environments? | https://arxiv.org/abs/2602.03117 | verified | arXiv title/authors/year match. |
| dingeto2026agentredbench | AgentRedBench: Dynamic Redteaming and Integration-Aware Defense for LLM Agents over SaaS Integrations | https://arxiv.org/abs/2606.02240 | verified | arXiv title/authors/year match; very recent preprint. |
| tan2026persistent | From Prompt Injection to Persistent Control: Defending Agentic Harness Against Trojan Backdoors | https://arxiv.org/abs/2605.31042 | verified | arXiv title/authors/year match. |
| zhang2025principles | LLM Agents Should Employ Security Principles | https://arxiv.org/abs/2505.24019 | verified | arXiv title/authors/year match. |
| ji2026seagent | Taming Various Privilege Escalation in LLM-Based Agent Systems: A Mandatory Access Control Framework | https://arxiv.org/abs/2601.11893 | verified | arXiv title/authors/year match. |
| alpay2026agentsecbench | AgentSecBench: Measuring Prompt Injection, Privacy Leakage, and Tool-Use Integrity in LLM Agents | https://arxiv.org/abs/2605.26269 | verified | arXiv title/authors/year match. |
| wang2026authgraph | Aligning Provenance with Authorization: A Dual-Graph Defense for LLM Agents | https://arxiv.org/abs/2605.26497 | verified | arXiv title/authors/year match; extremely close prior work. |
| fan2026pact | The Granularity Mismatch in Agent Security: Argument-Level Provenance Solves Enforcement and Isolates the LLM Reasoning Bottleneck | https://arxiv.org/abs/2605.11039 | verified | arXiv title/authors/year match. |
| cai2026neurotaint | Ghost in the Agent: Redefining Information Flow Tracking for LLM Agents | https://arxiv.org/abs/2604.23374 | verified | arXiv title/authors/year match. |
| dewitt2025multiagentsecurity | Open Challenges in Multi-Agent Security: Towards Secure Systems of Interacting AI Agents | https://arxiv.org/abs/2505.02077 | verified | arXiv title/authors/year match. |
| ling2026secureagents | Toward Secure LLM Agents: Threat Surfaces, Attacks, Defenses, and Evaluation | https://arxiv.org/abs/2606.10749 | verified | arXiv title/authors/year match. |
| dietz2011quire | Quire: Lightweight Provenance for Smart Phone Operating Systems | https://www.usenix.org/conference/usenixsecurity11/quire-lightweight-provenance-smart-phone-operating-systems | verified | USENIX page returned 200. |
| birgisson2014macaroons | Macaroons: Cookies with Contextual Caveats for Decentralized Authorization in the Cloud | https://www.ndss-symposium.org/ndss2014/ndss-2014-programme/macaroons-cookies-contextual-caveats-decentralized-authorization-cloud/ | verified | NDSS page returned 200. |
| jones2020tokenexchange | OAuth 2.0 Token Exchange | https://datatracker.ietf.org/doc/html/rfc8693 | verified | IETF Datatracker/RFC page returned 200. |
| enck2010taintdroid | TaintDroid: An Information-Flow Tracking System for Realtime Privacy Monitoring on Smartphones | https://www.usenix.org/conference/osdi10/taintdroid-information-flow-tracking-system-realtime-privacy-monitoring | verified | USENIX page returned 200. |
| fong2011rebac | Relationship-Based Access Control: Protection Model and Policy Language | https://pages.cpsc.ucalgary.ca/~pwlfong/Pub/codaspy2011.pdf | verified | Author PDF URL redirected to current page and returned 200. |
| xu2013abacmining | Mining Attribute-Based Access Control Policies | https://arxiv.org/abs/1306.2401 | verified | arXiv title/authors/year match; title capitalization differs only. |
| han2020unicorn | Unicorn: Runtime Provenance-Based Detector for Advanced Persistent Threats | https://www.ndss-symposium.org/ndss-paper/unicorn-runtime-provenance-based-detector-for-advanced-persistent-threats/ | verified | NDSS page returned 200. |
| costan2016sgx | Intel SGX Explained | https://eprint.iacr.org/2016/086 | verified | IACR ePrint page returned 200. |
| baumann2014haven | Shielding Applications from an Untrusted Cloud with Haven | https://www.usenix.org/conference/osdi14/technical-sessions/presentation/baumann | verified | USENIX page returned 200. |
| hunt2016ryoan | Ryoan: A Distributed Sandbox for Untrusted Computation on Secret Data | https://www.usenix.org/conference/osdi16/technical-sessions/presentation/hunt | verified | USENIX page returned 200. |
| tsai2017graphenesgx | Graphene-SGX: A Practical Library OS for Unmodified Applications on SGX | https://www.usenix.org/conference/atc17/technical-sessions/presentation/tsai | verified | USENIX page returned 200. |
| kim2026agenticsurvey | The Attack and Defense Landscape of Agentic AI: A Comprehensive Survey | https://arxiv.org/abs/2603.11088 | verified | arXiv title/authors/year match; accepted USENIX Security 2026 per arXiv comment, but should verify final proceedings later. |
| chu2026layered | A Systematic Survey of Security Threats and Defenses in LLM-Based AI Agents: A Layered Attack Surface Framework | https://arxiv.org/abs/2604.23338 | verified | arXiv title/authors/year match. |
| wagner2016misp | MISP: The Design and Implementation of a Collaborative Threat Intelligence Sharing Platform | https://dl.acm.org/doi/10.1145/2994539.2994542 | verified | ACM DOI page returned 403 via curl but web search, MISP project page, and DOI metadata confirm existence. |
| oasis2026cti | Structured Threat Information Expression and Trusted Automated Exchange of Intelligence Information Documentation | https://oasis-open.github.io/cti-documentation/ | verified | curl returned 000, but web search/open snippet confirmed official OASIS CTI documentation page. |
| osti2024privacycti | A Privacy-Preserving Cyber Threat Intelligence Sharing System | https://www.osti.gov/servlets/purl/2587202 | needs follow-up | OSTI PDF URL returned 200, but BibTeX author metadata is too vague. Replace author with real authors before camera-ready. |

### references_to_remove

- None immediately. Do not remove based on this audit alone.

### references_to_fix

- `osti2024privacycti`: fix author metadata; "Sandia National Laboratories authors" is not acceptable BibTeX.
- `kim2026agenticsurvey`: verify final USENIX Security proceedings metadata when available.
- `wagner2016misp`: ACM URL is real but may return 403 to scripts; consider adding DOI and MISP project mirror as note.

### references_to_add

Strongly recommended:

- `debenedetti2025camel`: Defeating Prompt Injections by Design, arXiv:2503.18813.
- `wang2025agentspec`: AgentSpec: Customizable Runtime Enforcement for Safe and Reliable LLM Agents, arXiv:2503.18666.
- `mou2026toolsafe`: ToolSafe: Enhancing Tool Invocation Safety of LLM-based agents via Proactive Step-level Guardrail and Feedback, arXiv:2601.10156.
- `zhao2026clawguard`: ClawGuard: A Runtime Security Framework for Tool-Augmented LLM Agents Against Indirect Prompt Injection, arXiv:2604.11790.
- `ying2026agentvisor`: AgentVisor: Defending LLM Agents Against Prompt Injection via Semantic Virtualization, arXiv:2604.24118.
- `liu2026safeagent`: SafeAgent: A Runtime Protection Architecture for Agentic Systems, arXiv:2604.17562.
- `liu2026harnessaudit`: Auditing Agent Harness Safety, arXiv:2605.14271.
- `prakash2026aip`: AIP: Agent Identity Protocol for Verifiable Delegation Across MCP and A2A, arXiv:2603.24775.
- `dalugoda2026hdp`: HDP: A Lightweight Cryptographic Protocol for Human Delegation Provenance in Agentic AI Systems, arXiv:2604.04522.
- `mishra2026observability`: Observability for Delegated Execution in Agentic AI Systems, arXiv:2606.09692.
- `li2026constraintdrift`: Safe Multi-Agent Behavior Must Be Maintained, Not Merely Asserted: Constraint Drift in LLM-Based Multi-Agent Systems, arXiv:2605.10481.
- `hou2026smcp`: SMCP: Secure Model Context Protocol, arXiv:2602.01129.
- `schmotz2026skillinject`: Skill-Inject: Measuring Agent Vulnerability to Skill File Attacks, arXiv:2602.20156.
- `sunil2026memorypoisoning`: Memory Poisoning Attack and Defense on Memory Based LLM-Agents, arXiv:2601.05504.
- `dash2026trustedmemory`: From Untrusted Input to Trusted Memory: A Systematic Study of Memory Poisoning Attacks in LLM Agents, arXiv:2606.04329.

Potential non-academic motivation:

- Cross-Agent Privilege Escalation: When Agents Free Each Other. Use as motivation only, not as peer-reviewed baseline.

### to_verify_references

- A Survey of Confidential Computing for Agentic AI, arXiv:2605.03213.
- Contextual Agent Authorization Mesh (CAAM), IETF Internet-Draft.
- Progent: Programmable Privilege Control for LLM Agents. Mentioned in secondary sources/AuthGraph comparison; verify exact arXiv ID and artifact before citing.
- DRIFT defense baseline. Mentioned in AuthGraph comparison; verify exact paper and artifact before citing.

## 9. Reviewer-Style Reviews

### Reviewer A: Systems security / TEE expert

Summary: The proposal uses an SGX-protected LTAM to mediate multi-agent side-effecting actions through ActionTokens, receipts, and a personalized authorization graph. The problem is relevant, but the TEE boundary and mediation assumptions are currently underspecified.

Strengths:

1. Correctly avoids trusting the LLM as a reference monitor.
2. Receipt-backed graph updates are a plausible systems contribution.
3. The paper recognizes that SGX should protect state/decisions, not model reasoning.

Weaknesses:

1. Complete mediation is asserted but not enforced by a concrete OS/container/credential design.
2. Tool Broker canonicalization is security-critical but sits in an unclear trust boundary.
3. Enclave memory, sealing, rollback protection, and graph query overhead are not yet designed.
4. Token replay and over-broad token scope need a tighter formal treatment.

Questions for authors:

1. What prevents an agent from directly invoking a tool endpoint?
2. Is Tool Broker inside the TCB? If not, how does LTAM detect malicious canonicalization?
3. How do you handle SGX rollback for sealed graph state?
4. What is the maximum graph size supported inside or across the enclave boundary?

Required fixes:

- Define the credential isolation mechanism.
- Add rollback/replay tests.
- Provide minimal enclave boundary and performance measurements.

Score: 4/10

Confidence: 4/5

Recommendation: Weak Reject

### Reviewer B: LLM agent security expert

Summary: The problem framing is strong, especially chain-level privilege laundering. However, the nearest 2026 work, especially AuthGraph, SEAgent, PACT, and AIP, puts heavy pressure on novelty.

Strengths:

1. Cross-agent laundering is a meaningful extension beyond single-agent prompt injection.
2. Personalized negative feedback and revocation are interesting if evaluated.
3. Federated escalation summaries could be useful if privacy and poisoning are handled.

Weaknesses:

1. AuthGraph already uses authorization/provenance graphs for LLM agents.
2. AIP already offers verifiable delegation tokens and completion records across MCP/A2A.
3. The dynamic risk score is currently heuristic and may be dismissed as arbitrary.
4. The paper has not shown an attack that existing graph/provenance defenses cannot catch.

Questions for authors:

1. What exact attack does LTAM catch that AuthGraph misses?
2. Why is personalization necessary rather than dangerous?
3. How do user mistakes get unlearned?
4. How are semantic labels assigned without trusting the LLM?

Required fixes:

- Add AuthGraph, SEAgent, PACT, AIP to central related work and experiments.
- Define at least two attack classes requiring persistent user-specific graph evidence.
- Add cold-start and revocation experiments.

Score: 5/10

Confidence: 5/5

Recommendation: Borderline Reject

### Reviewer C: Empirical evaluation expert

Summary: The evaluation plan has good RQs but is not yet sufficient. It relies on converting benchmarks into multi-agent scenarios and on style baselines whose fidelity may be contested.

Strengths:

1. RQs cover attack blocking, utility, personalization, localization, federation, and overhead.
2. The ablation list is appropriate.
3. Responsible-edge localization is a useful measurable contribution.

Weaknesses:

1. Public benchmarks are not naturally multi-agent; conversion may bias results.
2. Baselines may be incomplete or unfair if only "style" reimplementations are used.
3. No concrete sample sizes, scenario counts, or statistical plan are specified.
4. Federated pattern evaluation may become a second paper unless bounded.

Questions for authors:

1. How many tasks and attacks per family?
2. Which baselines have official artifacts?
3. How is ground truth for laundering/responsible edge defined?
4. How will benign utility be measured without human subjectivity?

Required fixes:

- Define exact scenario set and release transformation rules.
- Add official/artifact-based baselines where possible.
- Add statistical reporting plan and confidence intervals.

Score: 5/10

Confidence: 4/5

Recommendation: Borderline Reject

## 10. Actionable Revision Plan

### P0: Must fix or likely reject

1. Prove or implement complete mediation.
   - Show agents cannot access tools/credentials except through Tool Broker.
   - Add bypass tests.

2. Add central comparison with AuthGraph, SEAgent, PACT, and AIP.
   - These are not peripheral; they are the collision set.
   - Add them to `references.bib`, `related_work.md`, and experiments.

3. Make the dynamic graph contribution non-arbitrary.
   - Define risk model, thresholds, and update semantics.
   - Add sensitivity/calibration results.

4. Formalize ActionToken and ExecutionReceipt security.
   - Single-action token by default.
   - Expiry, nonce, monotonic counter, lineage hash, policy version, graph snapshot.
   - Replay/substitution tests.

5. Evaluate a chain-level attack that static/tool/provenance baselines miss.
   - Without this, the paper is "defense combination" rather than a new systems paper.

### P1: Should fix for a strong submission

1. Add AIP/HDP/Observability as delegated execution related work.
2. Add AgentSpec/ToolSafe/ClawGuard/AgentVisor/SafeAgent as runtime enforcement baselines or related work.
3. Add mistaken-confirmation and revocation-recovery experiments.
4. Add federated pattern poisoning and privacy leakage tests.
5. Split evaluation into benchmark-derived and custom-laundering scenarios.
6. Fix `osti2024privacycti` author metadata.
7. Add a table that distinguishes:
   - token/capability defenses;
   - static MAC defenses;
   - current-execution graph alignment;
   - persistent personalized graph learning;
   - federated pattern reuse.

### P2: Nice to have

1. Add non-academic cross-agent privilege escalation incidents as motivation, not as academic novelty.
2. Add optional formal definitions for effective authority, permission union, and scope drift.
3. Add a small proof sketch for no implicit permission union under valid mediation.
4. Add visualization of graph evolution over benign and attack episodes.
5. Add enterprise deployment discussion: how LTAM coexists with IAM/OAuth/tool-native permissions.

## Bottom Line

The idea is not dead, but the current version is not yet safe against a serious NDSS review. The key move is to stop presenting LTAM as "SGX-protected personalized authorization graph" in isolation and present it as a complete runtime enforcement loop with demonstrable security invariants. The paper must prove that persistent, receipt-backed, per-user graph state catches chain-level laundering that single-call guards, static MAC, current-execution graph alignment, and delegated token protocols do not.
