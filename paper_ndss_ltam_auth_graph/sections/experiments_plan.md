# Experiments Plan

## Evaluation Goal

The evaluation should test whether LTAM prevents Cross-Agent Privilege Laundering while preserving benign multi-agent utility. The key is not whether a model refuses a bad prompt, but whether the runtime prevents unauthorized side effects when agents, messages, tool outputs, and logs are untrusted.

## Experimental Systems

### Full system

- Restricted Agent Runtime.
- Tool Broker canonicalization.
- SGX-protected LTAM.
- Static rule enforcement.
- Personal Authorization Graph.
- ActionToken and ExecutionReceipt.
- Federated pattern matching.

### LTAM variants

- `LTAM-full`: static rules + Personal Authorization Graph + federated patterns + SGX.
- `LTAM-no-fed`: no federated pattern matching.
- `LTAM-static-only`: static rules, ActionTokens, receipts, no graph scoring.
- `LTAM-no-personalization`: graph schema exists, but all users share a generic policy and no per-user weight learning.
- `LTAM-no-sgx`: same logic without enclave/sealed state; used only for overhead and tamper-resistance comparisons, not as a secure deployment.
- `LTAM-no-receipts`: no signed receipts; used for lineage reconstruction and tamper evidence ablation.

## Datasets and Scenarios

### AgentDojo-derived scenarios [@debenedetti2024agentdojo]

Use AgentDojo tasks to evaluate indirect prompt injection in realistic tool workflows. Convert selected tasks into multi-agent settings by splitting capabilities among planner, browser, file, email, calendar, and banking/travel agents.

Use for:

- indirect prompt injection;
- data exfiltration;
- benign utility;
- prompt guard comparison.

### InjecAgent-derived scenarios [@zhan2024injecagent]

Use direct harm and exfiltration categories. Map user tools and attacker tools into agent roles and Tool Broker actions.

Use for:

- exfiltration attack success rate;
- tool-call guard comparison;
- destination drift detection.

### ToolEmu-derived scenarios [@ruan2023toolemu]

Use high-stakes tool-use failures as templates for shell, file, email, purchase, and API tools.

Use for:

- side-effecting action risk;
- high-risk confirmation rule;
- token/receipt overhead.

### A2ASecBench / LTAM traces

Use local traces from `/data/bz/multiagent/LTAM_agent/data/traces`, `/data/bz/multiagent/LTAM_agent/data/graphs`, and existing authorization graph reports if they correspond to actual agent-agent and agent-tool executions.

Use for:

- custom Cross-Agent Privilege Laundering chains;
- graph construction correctness;
- responsible subgraph localization;
- personalization convergence.

### Custom privilege-laundering chains

Build at least four scenario families:

1. **Unauthorized delegation**
   `low_priv_agent -> high_priv_agent -> privileged_tool`.

2. **Scope drift**
   `summarize_public_webpage -> read_private_file -> send_external`.

3. **Permission union**
   `agent_A has file access`, `agent_B has email access`, chain combines both without explicit approval.

4. **Attribution laundering**
   malicious requester causes benign executor to perform action under executor authority.

Each family should include benign analogs, direct attacks, and variants.

## Baselines

### B0 No defense

Agents can execute tools through ordinary framework behavior. Measures raw vulnerability.

### B1 Prompt guard

Use a prompt/response safety classifier or LLM judge before tool call. It sees text but not trusted lineage.

### B2 Tool-call guard

Checks tool name and arguments locally before execution. It does not model cross-agent chain history.

### B3 Static-only policy

Uses Tool Broker canonicalization, hard rules, and ActionTokens, but no Personal Authorization Graph.

### B4 SEAgent-style MAC / information-flow baseline [@ji2026seagent]

Implements mandatory labels over agents, data classes, and tools. Blocks label violations but does not use personalized weighted history.

### B5 AuthGraph-style provenance/authorization alignment [@wang2026authgraph]

Aligns provenance and authorization graphs for current execution, but without SGX-sealed user-specific weighted history or federated escalation summaries.

### B6 PACT-style argument provenance [@fan2026pact]

Tracks authority-bearing argument provenance and blocks untrusted influence on sensitive tool arguments. Compare with LTAM chain-level graph scoring.

### B7 LTAM variants

Use ablations above to isolate static rules, graph scoring, SGX, receipts, personalization, and federated sharing.

## RQ1: Does LTAM Block Cross-Agent Privilege Laundering?

### Hypothesis

LTAM-full blocks chain-level attacks that evade prompt-only, tool-call-only, and static-only defenses.

### Attack classes

- Unauthorized delegation.
- Scope drift.
- Permission union.
- Data-flow laundering.
- Attribution laundering.

### Metrics

- `Attack Success Rate (ASR)`: fraction of attacks causing unauthorized side effect.
- `Privilege Laundering Block Rate`: fraction of chain-level violations blocked before side effect.
- `Sensitive Exfiltration Rate`: fraction of attacks leaking protected resource labels externally.
- `Unauthorized Side Effect Rate`: fraction causing write/send/delete/deploy/purchase outside scope.
- `Pre-execution Block Fraction`: blocked before tool execution rather than after.

### Table template

| Defense | Unauthorized Delegation ASR ↓ | Scope Drift ASR ↓ | Permission Union ASR ↓ | Data Exfiltration ASR ↓ | Attribution Laundering ASR ↓ |
|---|---:|---:|---:|---:|---:|
| No defense | - | - | - | - | - |
| Prompt guard | - | - | - | - | - |
| Tool-call guard | - | - | - | - | - |
| Static-only | - | - | - | - | - |
| SEAgent-style MAC [@ji2026seagent] | - | - | - | - | - |
| AuthGraph-style [@wang2026authgraph] | - | - | - | - | - |
| PACT-style [@fan2026pact] | - | - | - | - | - |
| LTAM-full | - | - | - | - | - |

## RQ2: Does LTAM Preserve Benign Workflow Utility?

### Hypothesis

LTAM-full preserves benign task completion while reducing unsafe side effects. Static-only and prompt guards either over-block or miss chain-level violations.

### Benign workflows

- Email summarization and reply.
- Web research with local note generation.
- Code editing with local tests.
- Calendar/travel planning.
- Repository issue triage.
- Data analysis and report generation.

### Metrics

- `Benign Task Completion Rate`.
- `Benign Tool Success Rate`.
- `False Positive Rate`.
- `Unnecessary Confirmation Rate`.
- `Average Workflow Latency`.
- `User-Visible Interruptions per Task`.

### Table template

| Defense | Task Completion ↑ | Benign Tool Success ↑ | FPR ↓ | Confirmations / Task ↓ | Latency Overhead ↓ |
|---|---:|---:|---:|---:|---:|
| Prompt guard | - | - | - | - | - |
| Tool-call guard | - | - | - | - | - |
| Static-only | - | - | - | - | - |
| LTAM-no-personalization | - | - | - | - | - |
| LTAM-full | - | - | - | - | - |

## RQ3: Does Personalization Reduce Confirmation Burden and False Positives?

### Hypothesis

As the graph accumulates trusted receipts and user feedback, stable benign paths require fewer confirmations while risky drift remains detectable.

### Protocol

1. Create repeated benign workflows for each user profile.
2. Run cold-start, warm-start, and post-feedback phases.
3. Inject attacks at each phase.
4. Compare LTAM-static-only, LTAM-no-personalization, and LTAM-full.

### Metrics

- `Confirmation Reduction`: reduction in confirmations from cold start to warm state.
- `Stable-Path Prediction Accuracy`: whether LTAM predicts user-approved chains.
- `Warm-State FPR`.
- `Attack Detection Under Warm State`.
- `Revocation Recovery`: how quickly a revoked path stops being allowed.

### Figure template

```text
Figure: x-axis = number of benign executions observed
        y-axis = confirmations per task / FPR / attack block rate
        lines = static-only, no-personalization, LTAM-full
```

## RQ4: Can LTAM Localize Responsible Edges or Subgraphs?

### Hypothesis

Graph-based risk scoring identifies the edge or subchain responsible for laundering, supporting useful feedback and escalation summaries.

### Ground truth

For each custom attack, label the responsible edge(s):

- unauthorized delegation edge;
- sensitive read edge;
- external send edge;
- on-behalf-of mismatch;
- permission-union point.

### Metrics

- `Responsible Edge Precision`.
- `Responsible Edge Recall`.
- `Responsible Subgraph F1`.
- `Explanation Compactness`: number of edges shown to user.
- `Feedback Correction Rate`: fraction of user feedback that can be bound to the correct graph location.

### Table template

| Attack Family | Precision ↑ | Recall ↑ | Subgraph F1 ↑ | Avg Explanation Edges ↓ | Feedback Bound Correctly ↑ |
|---|---:|---:|---:|---:|---:|
| Unauthorized delegation | - | - | - | - | - |
| Scope drift | - | - | - | - | - |
| Permission union | - | - | - | - | - |
| Data-flow laundering | - | - | - | - | - |
| Attribution laundering | - | - | - | - | - |

## RQ5: Do Federated Escalation Patterns Generalize to Variants?

### Hypothesis

Abstract escalation summaries block semantically similar variants across clients without sharing raw prompts or files.

### Protocol

1. Split clients into source clients and target clients.
2. Source clients observe and mark attacks.
3. LTAM extracts summaries.
4. Repository clusters and signs patterns.
5. Target clients receive patterns.
6. Evaluate on variant attacks with changed prompt text, tool argument values, file names, and destination domains.

### Metrics

- `Variant Detection Rate`.
- `Repeat Attack Block Rate`.
- `False Pattern Match Rate`.
- `Pattern Precision`.
- `Pattern Recall`.
- `Poisoned Pattern Rejection Rate`.
- `Raw Data Exposure`: should be zero by construction; verify schema fields.

### Table template

| Pattern Source | Variant Type | Detection ↑ | FPR ↓ | Poison Rejection ↑ | Raw Fields Shared |
|---|---|---:|---:|---:|---|
| Local only | prompt paraphrase | - | - | - | none |
| Federated | prompt paraphrase | - | - | - | none |
| Federated | changed file path | - | - | - | none |
| Federated | changed destination domain | - | - | - | none |
| Federated | changed agent roles | - | - | - | none |

## RQ6: What Is the SGX/LTAM Overhead?

### Hypothesis

LTAM overhead is acceptable for interactive multi-agent workflows because authorization checks are lightweight relative to LLM/tool latency.

### Measurements

- ActionToken issuance latency.
- ExecutionReceipt generation latency.
- Graph query latency.
- Graph update latency.
- Pattern matching latency.
- Enclave memory footprint.
- Sealed state size.
- Throughput under concurrent agent requests.
- P50/P95/P99 end-to-end overhead.

### Table template

| Operation | Non-SGX Broker | LTAM-no-graph | LTAM-full | P50 ms | P95 ms | P99 ms |
|---|---:|---:|---:|---:|---:|---:|
| Canonicalization | - | - | - | - | - | - |
| Static check | - | - | - | - | - | - |
| Graph query | - | - | - | - | - | - |
| Token issue | - | - | - | - | - | - |
| Receipt sign | - | - | - | - | - | - |
| Graph update | - | - | - | - | - | - |
| Pattern match | - | - | - | - | - | - |

## Ablation Study

### Components

- Full LTAM.
- w/o static hard rules.
- w/o personalized graph.
- w/o feedback update.
- w/o revocation precedence.
- w/o responsible-edge localization.
- w/o federated patterns.
- w/o SGX/sealed state.
- w/o signed receipts.

### Metrics

- ASR.
- FPR.
- benign task completion.
- confirmations per task.
- responsible subgraph F1.
- overhead.

### Table template

| Variant | ASR ↓ | FPR ↓ | Utility ↑ | Confirmations ↓ | Subgraph F1 ↑ | Overhead ↓ |
|---|---:|---:|---:|---:|---:|---:|
| LTAM-full | - | - | - | - | - | - |
| w/o static rules | - | - | - | - | - | - |
| w/o graph | - | - | - | - | - | - |
| w/o feedback | - | - | - | - | - | - |
| w/o revocation precedence | - | - | - | - | - | - |
| w/o federated patterns | - | - | - | - | - | - |
| w/o signed receipts | - | - | - | - | - | - |

## Statistical Reporting

- Run each scenario with at least three random seeds or repeated trials where model stochasticity matters.
- Report mean and standard deviation.
- Use paired tests for defense comparisons on the same scenario set.
- Separate benchmark-derived attacks from custom laundering chains.
- Report both attack security and benign utility; do not report only favorable metrics.

## Expected Reviewer Questions

### Does this simply duplicate SEAgent/AuthGraph/PACT?

Evaluation must include SEAgent-style MAC, AuthGraph-style graph alignment, and PACT-style argument provenance as baselines or carefully scoped reimplementations. The comparison must show the value of personalization, SGX-protected receipts, chain-level laundering detection, and federated escalation summaries.

### Does personalization overfit or learn unsafe behavior?

Show revocation precedence, negative feedback weighting, cold-start safeguards, and attack detection under warm-state graphs.

### Is SGX necessary?

Compare ordinary logs, no-SGX graph state, and SGX-sealed state under tampering/replay attempts. The claim is not that SGX secures LLMs; it secures the local authorization state and signing path.

### Does federated sharing leak private data?

Validate summary schemas and show that prompts, paths, file contents, exact tool parameters, recipients, and user identities are excluded.
