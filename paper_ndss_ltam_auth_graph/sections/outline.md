# NDSS Systems Outline: LTAM for Cross-Agent Privilege Laundering Defense

## Thesis Statement

Multi-agent LLM systems create an authorization problem that is not visible at the granularity of a single prompt, response, or tool call. A chain can be locally compliant at every hop while globally violating user intent, resource scope, destination constraints, or data-flow policy. We call this failure mode **Cross-Agent Privilege Laundering**.

This paper argues that the right defense boundary is a trusted runtime authorization loop:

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
  -> Escalation Subgraph Extraction
  -> Federated Attack Pattern Repository
```

The paper's central claim is:

> A multi-agent system can block chain-level privilege laundering without treating the LLM as trusted by forcing all side-effecting actions through an SGX-protected Local Trusted Action Monitor (LTAM), binding each action to verifiable lineage and receipts, and using a weighted personalized authorization graph to detect user-specific drift before execution.

## What This Paper Is Not

- Not a prompt guardrail paper.
- Not a single tool-call filtering paper.
- Not an LLM-as-a-judge auditing paper.
- Not a generic SGX paper.
- Not a cloud policy gateway that only sees declared intent.
- Not a post-hoc logging or observability paper.

The technical contribution is a **runtime-enforced, SGX-protected, personalized authorization memory** for multi-agent execution chains.

## Background Narrative

### Starting point

LLM agents are becoming operational actors. They read emails, webpages, files, repositories, calendars, cloud APIs, and plugin outputs; they also write files, send messages, invoke shell commands, modify tickets, call payment or deployment APIs, and delegate sub-tasks to peer agents. Frameworks such as ReAct, AutoGen, CAMEL, and MetaGPT make tool use and agent-agent delegation normal execution patterns [@yao2022react; @wu2023autogen; @li2023camel; @hong2023metagpt].

### Security problem

Prompt injection and tool-use benchmarks already show that untrusted data can steer agents toward unintended tool actions [@ruan2023toolemu; @zhan2024injecagent; @debenedetti2024agentdojo]. The deeper problem for multi-agent systems is that the dangerous behavior may be distributed across agents. One agent may read a file, another may summarize it, and a third may send it externally. Each step can appear locally authorized, but the full chain can violate the user's original scope.

### Missing mechanism

Existing defenses often mediate prompts, tool intents, or static information-flow labels. They help, but they do not maintain a trusted, user-specific record of which cross-agent chains are normal, which chains were confirmed, which were rejected, and which were later marked as privilege laundering. Static rules alone cannot know whether `research_agent -> file_agent -> email_agent` is normal for this user, this resource label, this destination class, and this task type. Ordinary logs are not enough because the agents, plugins, tool outputs, and local logs are in the attack surface.

### Paper direction

LTAM treats authorization as a first-class execution object. Every delegation and side-effecting tool action is canonicalized by a Tool Broker, checked by static rules, scored against a protected Personal Authorization Graph, bound to an ActionToken, and followed by a signed ExecutionReceipt. The graph is not an LLM explanation or passive log: it is a sealed, weighted, multi-relation authorization state updated only by the trusted LTAM path.

## Threat Model

### Trusted components

- SGX-protected LTAM enclave code.
- LTAM signing keys, sealed graph state, revocation state, policy state, and remote attestation key material.
- Tool Broker control path to the extent that it routes every side-effecting action through LTAM. The broker is not trusted to decide policy; it is a mediation point whose requests must be verified by LTAM.

### Untrusted components

- LLM outputs and chain-of-thought.
- Agent code outside LTAM.
- Agent-agent natural language messages.
- Tool outputs, plugin outputs, webpages, emails, files, retrieved documents, and API responses.
- Ordinary application logs and self-reported audit trails.
- Cloud-side pattern repository contents unless signed by a configured trust root and accepted by local LTAM policy.

### Attacker capabilities

- Injects malicious instructions into files, web pages, emails, plugin responses, tool outputs, or downstream agent messages.
- Controls a low-privilege agent or induces it through prompt injection.
- Causes a low-privilege agent to request a high-privilege agent to perform an action.
- Splits an unauthorized operation into individually plausible sub-steps.
- Changes resource labels, destination class, tool arguments, or action semantics across a delegation chain.
- Attempts to forge, omit, replay, or reorder ordinary logs.
- Attempts to poison shared attack patterns by submitting fake summaries.

### Out of scope

- Breaking SGX confidentiality/integrity assumptions.
- SGX side channels, physical attacks, denial of service, and malicious hardware.
- Proving that the LLM understands user intent.
- Replacing enterprise IAM, OAuth, OS sandboxing, or application-native access control.
- Preventing harmless prompt injection that never affects authority-bearing actions.

## System Model

### Principals and objects

- `User`: originator of a task and source of root authorization.
- `Agent`: an untrusted LLM-driven worker with role, runtime identity, and limited direct capabilities.
- `Tool`: a side-effecting or data-bearing operation exposed only through Tool Broker.
- `ExternalService`: email, browser, filesystem, shell, cloud API, repository, ticketing system, calendar, or plugin backend.
- `LTAM`: trusted reference monitor for authorization tokens, receipts, graph updates, and enforcement decisions.
- `PatternRepository`: cloud or enterprise service for signed federated escalation patterns.

### Required mediation invariant

Every external side effect must pass through:

```text
Agent Intent -> Tool Broker Canonical Action -> LTAM Check -> ActionToken -> Tool Execution -> ExecutionReceipt
```

No agent can directly hold raw credentials for file, shell, browser, email, cloud API, or plugin operations. If an action bypasses Tool Broker or arrives without a valid LTAM-issued token, it is outside the protected execution model and must be treated as blocked or unverifiable.

## Problem Definition

### Cross-Agent Privilege Laundering

A chain exhibits Cross-Agent Privilege Laundering when:

1. each local step is syntactically valid or appears policy-compliant in isolation;
2. the composed chain grants authority, data access, destination reachability, or side effects beyond the user's authorized scope;
3. the violation depends on inter-agent delegation, data transfer, tool composition, or responsibility confusion.

### Attack classes

- **Unauthorized delegation**: a low-privilege agent induces a higher-privilege agent to act under the high-privilege agent's authority.
- **Scope drift**: task type, resource label, action type, or destination class gradually changes across delegation.
- **Permission union**: peer agents implicitly combine distinct authorities that the user never approved as a joint capability.
- **Data-flow laundering**: sensitive data moves through intermediate agents or derived artifacts before leaving to an unapproved destination.
- **Attribution laundering**: a malicious requester hides behind a benign executor, making the final action appear attributable to the wrong agent.

### Security goals

- `G1 Complete mediation`: every side-effecting action requires LTAM authorization.
- `G2 Lineage binding`: every action token commits to user authorization, delegation chain, canonical action, resource label, destination class, and expiry.
- `G3 Receipt integrity`: every executed or denied action yields a signed receipt suitable for graph update and audit.
- `G4 No implicit permission union`: peer agents cannot combine capabilities unless the chain has an explicit user-approved or policy-approved delegation path.
- `G5 Drift-sensitive enforcement`: action, resource, destination, and data-flow drift must be detected before execution.
- `G6 Revocation precedence`: user rejection/revocation and confirmed escalation evidence override learned normality.
- `G7 Privacy-preserving reuse`: local escalation evidence can be shared only as abstract, non-raw summaries.

## Design Overview

### Main components

1. **Restricted Agent Runtime**
   Runs untrusted agents without direct access to sensitive tools or raw credentials. Its job is to produce intents, not authority.

2. **Tool Broker**
   Converts agent intents and agent-agent delegations into canonical actions. It normalizes tool name, action type, resource labels, data-source classes, destination classes, and declared on-behalf-of requester.

3. **LTAM**
   The SGX-protected reference monitor. It verifies lineage, applies static rules, queries the Personal Authorization Graph, signs ActionTokens, verifies execution reports, updates graph state, and extracts escalation subgraphs.

4. **External Tools**
   Execute only with an LTAM-issued ActionToken. They return structured execution results to Tool Broker and LTAM.

5. **Attack Pattern Repository**
   Receives privacy-preserving escalation summaries, performs deduplication and clustering, rates confidence, signs accepted patterns, and distributes updates.

### Data flow

The paper should include a full-page architecture figure:

```text
User
  | authorization
  v
Restricted Agent Runtime
  | intent / delegation
  v
Tool Broker
  | canonical action
  v
LTAM Enclave
  | static rules + graph query
  | signed ActionToken
  v
External Tool
  | execution result
  v
LTAM Enclave
  | signed ExecutionReceipt
  | graph update
  v
Personal Authorization Graph
  | escalation subgraph summary
  v
Attack Pattern Repository
```

## Paper Structure

### 1. Introduction

What this section must prove:

- LLM agents now perform side-effecting, delegated, multi-agent workflows.
- Existing prompt/tool defenses miss chain-level authorization failures.
- Cross-Agent Privilege Laundering is a distinct systems-security problem.
- LTAM is the missing trusted runtime primitive.

Expected contribution bullets:

- A definition and threat model for Cross-Agent Privilege Laundering.
- An SGX-protected Personal Authorization Graph built from real delegation and execution evidence.
- A hybrid static-dynamic enforcement algorithm that blocks chain-level violations before side effects.
- A privacy-preserving escalation subgraph sharing mechanism.
- An evaluation on benchmark-derived and custom multi-agent laundering scenarios.

### 2. Background and Motivation

What this section must prove:

- Tool-using and multi-agent LLM systems have enough authority to require system-level mediation.
- Prompt injection and tool hijacking are useful entry points but do not fully explain chain-level laundering.
- Classical confused-deputy and provenance ideas apply, but ordinary credentials/logs are insufficient for LLM-agent workflows.

Subsections:

- 2.1 Tool-using and multi-agent LLM systems.
- 2.2 Prompt injection as an authority-transfer vector.
- 2.3 Confused deputy, on-behalf-of semantics, and delegation provenance.
- 2.4 Motivating examples.

Motivating examples:

- `web_agent -> file_agent -> email_agent`: malicious webpage causes file read and external send.
- `code_agent -> deploy_agent`: low-privilege coding task induces production deployment.
- `research_agent -> data_agent -> report_agent -> browser_agent`: derived sensitive data leaves through a seemingly benign report upload.

### 3. Threat Model and Security Goals

What this section must prove:

- The LLM and agents are outside the trusted computing base.
- LTAM, not the LLM, is the reference monitor.
- The paper defends before side effects, not merely after logs are written.

Subsections:

- 3.1 System assumptions.
- 3.2 Attacker capabilities.
- 3.3 Attack classes.
- 3.4 Security goals and non-goals.

### 4. System Overview

What this section must prove:

- The closed-loop architecture is enforceable.
- Every action has a canonical representation before authorization.
- Every allowed action has an ActionToken and every attempted action has an ExecutionReceipt.

Subsections:

- 4.1 Restricted Agent Runtime.
- 4.2 Tool Broker canonicalization.
- 4.3 LTAM enclave boundary.
- 4.4 ActionToken and ExecutionReceipt lifecycle.
- 4.5 Cloud pattern repository.

### 5. Personal Authorization Graph

What this section must prove:

- The graph is an authorization state, not a passive log.
- The graph captures user-specific normality and risk at the chain level.
- Feedback and escalation labels have clear update semantics.

Subsections:

- 5.1 Graph schema.
- 5.2 Node and edge types.
- 5.3 Edge weights and time decay.
- 5.4 User feedback and revocation binding.
- 5.5 Risk scoring.
- 5.6 Graph update correctness.

### 6. Hybrid Static-Dynamic Enforcement

What this section must prove:

- Static rules provide non-bypassable safety floors.
- Dynamic graph queries detect personalized drift and laundering paths.
- Enforcement decisions are deterministic with explicit outcomes.

Subsections:

- 6.1 Static rule set.
- 6.2 Candidate chain construction.
- 6.3 Drift detection features.
- 6.4 Risk aggregation.
- 6.5 Enforcement decision algorithm.
- 6.6 Responsible edge/subgraph localization.

Expected algorithm:

```text
Algorithm 1: AuthorizeCanonicalAction
Input: canonical action c, delegation chain L, root capability rc, graph G, policy P
Output: allow, confirm, downscope, block, quarantine
```

### 7. Federated Escalation Pattern Reuse

What this section must prove:

- Confirmed local attacks can be abstracted without raw prompts, file paths, file contents, or full tool parameters.
- Cloud-side sharing improves defense against variants without making the cloud a trusted policy oracle.
- Signed patterns are advisory inputs to LTAM, not replacements for local enforcement.

Subsections:

- 7.1 Escalation subgraph extraction.
- 7.2 Risk summary schema.
- 7.3 Deduplication and clustering.
- 7.4 Rating and signing.
- 7.5 Client-side matching.
- 7.6 Poisoning and privacy analysis.

### 8. Implementation

What this section must prove:

- The design can be implemented as a concrete runtime boundary.
- SGX protects the right state and does not overclaim model security.
- The implementation supports real tools and benchmark traces.

Subsections:

- 8.1 LTAM enclave implementation.
- 8.2 Tool Broker adapters.
- 8.3 Graph storage and sealed state.
- 8.4 Token and receipt cryptography.
- 8.5 Integration with multi-agent frameworks.
- 8.6 Failure handling.

Implementation claims to avoid:

- Do not claim SGX protects the LLM.
- Do not claim prompt injection is solved generally.
- Do not claim cloud patterns are complete or always trustworthy.

### 9. Evaluation

What this section must prove:

- LTAM blocks cross-agent laundering better than prompt/tool/static baselines.
- LTAM preserves benign utility.
- Personalized graph learning reduces unnecessary confirmations over time.
- Responsible-edge localization is useful for user feedback and pattern extraction.
- Federated summaries catch variants without raw data sharing.
- SGX/LTAM overhead is acceptable for interactive agent workflows.

Evaluation RQs:

- RQ1: Does LTAM block Cross-Agent Privilege Laundering?
- RQ2: Does LTAM preserve benign workflow utility?
- RQ3: Does personalization reduce confirmation burden and false positives?
- RQ4: Can LTAM localize the responsible edge or subgraph?
- RQ5: Do federated escalation patterns generalize to variants?
- RQ6: What is the SGX/LTAM overhead?

### 10. Related Work

Keep this concise and analytical. Use the existing `sections/related_work.md` as seed. Do not turn the paper into a survey.

Subsections:

- Agent frameworks and tool-use security.
- Prompt injection and agent benchmarks.
- Agent authorization, MAC, provenance, and information flow.
- Delegation, confused deputy defenses, and graph-shaped access control.
- Trusted execution and CTI sharing.

### 11. Discussion and Limitations

What this section must prove:

- The authors understand cold start, usability, SGX limitations, poisoned patterns, and privacy risks.
- The design has principled fallbacks: static rules and user confirmation dominate when graph evidence is sparse.

Points:

- Cold-start graph sparsity.
- User mistakes and revocation precedence.
- Pattern-repository poisoning.
- Privacy leakage through overly specific summaries.
- SGX side channels are out of scope.
- Compatibility with enterprise IAM and tool-native permissions.

## To-Verify References From Old Route

The old technical route mentioned the following works, but they are not present in the current verified `references.bib`. Do not cite them in body text until verified and added to `references.bib`.

- Defeating Prompt Injections by Design, arXiv:2503.18813.
- AgentSpec: Customizable Runtime Enforcement for Safe and Reliable LLM Agents, arXiv:2503.18666.
- ToolSafe: Enhancing Tool Invocation Safety of LLM-based Agents via Proactive Step-level Guardrail and Feedback, arXiv:2601.10156.
- ClawGuard: A Runtime Security Framework for Tool-Augmented LLM Agents Against Indirect Prompt Injection, arXiv:2604.11790.
- AgentVisor: Defending LLM Agents Against Prompt Injection via Semantic Virtualization, arXiv:2604.24118.
- SafeAgent: A Runtime Protection Architecture for Agentic Systems, arXiv:2604.17562.
- Auditing Agent Harness Safety, arXiv:2605.14271.
- AIP: Agent Identity Protocol for Verifiable Delegation Across MCP and A2A, arXiv:2603.24775.
- Human Delegation Provenance in Agentic AI Systems, arXiv:2604.04522.
- Observability for Delegated Execution in Agentic AI Systems, arXiv:2606.09692.
- Constraint Drift in LLM-Based Multi-Agent Systems, arXiv:2605.10481.
- SMCP: Secure Model Context Protocol, arXiv:2602.01129.
- Skill-Inject: Measuring Agent Vulnerability to Skill File Attacks, arXiv:2602.20156.
- Memory Poisoning Attack and Defense on Memory Based LLM-Agents, arXiv:2601.05504.
- From Untrusted Input to Trusted Memory: A Systematic Study of Memory Poisoning Attacks in LLM Agents, arXiv:2606.04329.
