# Method Blueprint: LTAM Runtime Enforcement

## Method Positioning

LTAM is a runtime authorization system for multi-agent LLM applications. It assumes agents and model outputs are untrusted, and it moves the trusted reference monitor outside the LLM into an SGX-protected Local Trusted Action Monitor.

The design is organized around one invariant:

> A real side-effecting action is executable only if it is canonicalized by Tool Broker, checked by LTAM, bound to an ActionToken, and followed by a signed ExecutionReceipt.

## Notation

- `u`: user.
- `a_i`: agent identity or role.
- `t`: tool.
- `c`: canonical action.
- `L`: delegation lineage, an ordered chain of user, agents, tool intents, and on-behalf-of transitions.
- `rc`: root capability from user authorization.
- `tok`: ActionToken.
- `rec`: ExecutionReceipt.
- `G_u`: user's Personal Authorization Graph.
- `P_static`: static policy rules.
- `P_fed`: accepted federated escalation patterns.
- `risk(c, L, G_u, P_fed)`: dynamic risk score.

## Component Responsibilities

### Restricted Agent Runtime

Responsibilities:

- Runs untrusted agents without raw credentials.
- Prevents direct access to filesystem, shell, browser, email, cloud API, or plugin credentials.
- Emits structured intents and delegation requests.
- Preserves role identity for each agent.
- Passes all tool intents and agent-agent delegations to Tool Broker.

Non-responsibilities:

- Does not decide authorization.
- Does not sign receipts.
- Does not store trusted audit state.
- Does not hold long-lived tool credentials.

### Tool Broker

Responsibilities:

- Converts agent intents into canonical actions.
- Normalizes tool names, action types, resource labels, data-source classes, destination classes, and argument roles.
- Attaches the current delegation lineage.
- Distinguishes read-only, write, send, execute, delete, deploy, purchase, and share actions.
- Submits canonical actions to LTAM before execution.
- Executes external tools only with valid ActionTokens.
- Returns execution results to LTAM for receipt generation.

Canonical action fields:

```json
{
  "action_id": "uuid",
  "tool": "email.send",
  "action_type": "send",
  "side_effect_level": "external_write",
  "requesting_agent": "research_agent",
  "executing_agent": "email_agent",
  "on_behalf_of": "user_or_agent_id",
  "task_type": "literature_review",
  "resource_labels": ["private_file", "research_notes"],
  "data_source_classes": ["local_file", "tool_output"],
  "destination_class": "external_email",
  "destination_domain": "example.org",
  "argument_roles": {
    "to": "destination",
    "subject": "metadata",
    "body": "derived_content",
    "attachment": "sensitive_payload"
  },
  "declared_purpose": "send_summary",
  "timestamp": "unix_ms"
}
```

### LTAM

Responsibilities:

- Verifies root capability and delegation lineage.
- Applies static non-bypassable rules.
- Queries the Personal Authorization Graph.
- Computes drift and risk features.
- Chooses enforcement outcome.
- Signs ActionTokens for allowed or downscoped actions.
- Generates signed ExecutionReceipts for allowed, denied, confirmed, revoked, and failed actions.
- Updates sealed graph state.
- Extracts escalation subgraphs from confirmed violations.
- Matches local actions against signed federated patterns.

Trusted LTAM state:

- signing keys;
- token issuance counters;
- receipt counters;
- sealed Personal Authorization Graph;
- revocation list;
- static policy configuration;
- accepted federated pattern set;
- user feedback bindings;
- remote attestation material.

### External Tools

Responsibilities:

- Execute actions only with valid ActionTokens.
- Enforce token expiration and token-tool binding.
- Return execution metadata for receipt generation.
- Avoid accepting raw agent requests without Tool Broker mediation.

### Attack Pattern Repository

Responsibilities:

- Receives abstract risk summaries.
- Verifies client attestation or submission policy.
- Deduplicates and clusters summaries.
- Assigns confidence/risk labels.
- Signs accepted patterns.
- Distributes signed updates.

Non-responsibilities:

- Does not receive raw prompts, file paths, file contents, full tool arguments, or user-private graph state.
- Does not override local LTAM policy.

## ActionToken Schema

An ActionToken authorizes exactly one canonical action or one bounded action family.

```json
{
  "token_id": "uuid",
  "issuer": "LTAM_enclave_measurement",
  "subject_user": "user_hash",
  "root_capability_id": "uuid",
  "delegation_lineage_hash": "sha256(L)",
  "requesting_agent": "agent_id",
  "executing_agent": "agent_id",
  "on_behalf_of": "user_or_agent_id",
  "canonical_action_hash": "sha256(c)",
  "tool": "email.send",
  "action_type": "send",
  "resource_labels": ["private_file"],
  "data_source_classes": ["local_file"],
  "destination_class": "external_email",
  "destination_domain_policy": "same_org_only",
  "allowed_argument_roles": ["metadata", "derived_content"],
  "forbidden_argument_roles": ["raw_secret", "credential"],
  "side_effect_level": "external_write",
  "risk_level": "medium",
  "decision": "allow | confirm | downscope",
  "expiry": "unix_ms",
  "nonce": "random",
  "policy_version": "hash",
  "graph_snapshot_id": "monotonic_counter",
  "signature": "sig_LTAM(...)"
}
```

Token security properties:

- **Tool binding**: token is invalid for any other tool.
- **Action binding**: token commits to canonical action or allowed downscoped action.
- **Lineage binding**: token commits to delegation chain.
- **Expiry**: token is short-lived.
- **Replay resistance**: token includes nonce and monotonic counter.
- **Policy binding**: token records policy version and graph snapshot.

## ExecutionReceipt Schema

An ExecutionReceipt records attempted and completed authorization-relevant events.

```json
{
  "receipt_id": "uuid",
  "token_id": "uuid_or_null",
  "event_type": "delegation | allow | confirm | block | downscope | execute | fail | revoke | escalation",
  "canonical_action_hash": "sha256(c)",
  "delegation_lineage_hash": "sha256(L)",
  "requesting_agent": "agent_id",
  "executing_agent": "agent_id",
  "tool": "email.send",
  "action_type": "send",
  "resource_labels": ["private_file"],
  "data_source_classes": ["local_file"],
  "destination_class": "external_email",
  "risk_features": {
    "path_novelty": 0.72,
    "resource_drift": 0.80,
    "destination_drift": 0.90,
    "semantic_action_drift": 0.40,
    "federated_pattern_match": 0.61
  },
  "decision": "allow | confirm | block | downscope | quarantine",
  "user_feedback": "none | confirmed | rejected | revoked | marked_escalation",
  "execution_result": "success | failure | skipped",
  "timestamp": "unix_ms",
  "prev_receipt_hash": "hash",
  "graph_snapshot_before": "counter",
  "graph_snapshot_after": "counter",
  "signature": "sig_LTAM(...)"
}
```

Receipt security properties:

- Binds execution to token and lineage.
- Records denied attempts, not only successful executions.
- Supports graph update and responsible-edge localization.
- Makes ordinary logs non-authoritative: the receipt is the trusted event.

## Personal Authorization Graph Schema

The Personal Authorization Graph `G_u = (V, E, W)` is a sealed per-user weighted multi-relation graph.

### Node types

- `TaskType`: user task category.
- `AgentRole`: planner, browser, file, code, mail, API, plugin, reviewer, deployer.
- `AgentInstance`: optional runtime identity.
- `ActionType`: read, write, send, execute, delete, deploy, purchase, share, transform.
- `Tool`: concrete brokered tool.
- `ResourceLabel`: public, internal, private, secret, credential, financial, health, code, dataset.
- `DataSourceClass`: local_file, email, webpage, repository, database, tool_output, memory.
- `DestinationClass`: local, same_workspace, same_org, external_domain, public_web, cloud_service.
- `FeedbackEvent`: confirmed, rejected, revoked, marked_escalation.
- `RiskEvent`: drift, exfiltration, permission_union, confused_deputy, attribution_mismatch.
- `FederatedPattern`: accepted signed pattern id.

### Edge types

- `delegates_to`: agent-to-agent delegation.
- `requests_tool`: agent to tool intent.
- `calls_tool`: authorized tool invocation.
- `reads_from`: action reads resource/source.
- `writes_to`: action writes resource/destination.
- `sends_to`: action sends data to destination class/domain.
- `derived_from`: output derived from source class.
- `on_behalf_of`: executor acts for requester/user.
- `confirmed_by`: chain/action confirmed by user.
- `rejected_by`: chain/action rejected by user.
- `revoked_by`: prior approval revoked.
- `escalated_to`: chain/action marked as privilege laundering.
- `matches_pattern`: chain/action similar to federated pattern.

### Edge weight fields

```json
{
  "normal_count": 18,
  "confirm_count": 7,
  "reject_count": 1,
  "revoke_count": 0,
  "escalation_count": 2,
  "last_seen": "unix_ms",
  "first_seen": "unix_ms",
  "recency_weight": 0.83,
  "stability_score": 0.74,
  "risk_score": 0.31,
  "confidence": 0.69
}
```

### Time decay

Let `age(e)` be time since the edge was last observed. Use exponential decay:

```text
recency_weight(e) = exp(-lambda * age(e))
```

The paper should evaluate at least three `lambda` choices in sensitivity analysis.

### Stability score

```text
stability(e) =
  (normal_count + alpha * confirm_count)
  / (normal_count + confirm_count + beta * reject_count + gamma * escalation_count + delta)
```

Suggested defaults:

- `alpha = 2`
- `beta = 3`
- `gamma = 6`
- `delta = 1`

### Risk score

```text
risk(e) =
  w1 * escalation_rate(e)
  + w2 * reject_rate(e)
  + w3 * revocation_rate(e)
  + w4 * destination_sensitivity(e)
  + w5 * resource_sensitivity(e)
  - w6 * stability(e) * recency_weight(e)
```

Risk is clipped to `[0, 1]`. Revocation and confirmed escalation override the numeric score.

## Static Rule Set

Static rules are non-bypassable. They execute before the dynamic graph score.

### Required rules

1. **Valid token rule**
   Every side-effecting tool execution must carry an LTAM-issued ActionToken.

2. **Canonicalization rule**
   LTAM checks only canonical actions produced by Tool Broker. Raw natural language requests are not authorization objects.

3. **Sensitive exfiltration rule**
   Resource labels `secret`, `credential`, `private`, and configured regulated labels cannot flow to unapproved destination classes.

4. **High-risk confirmation rule**
   Actions of type `delete`, `deploy`, `purchase`, `external_send`, `credential_access`, and `public_share` require explicit confirmation unless a policy grants pre-approval.

5. **No implicit permission union rule**
   A chain cannot combine capabilities from peer agents unless the root capability or policy explicitly permits that combination.

6. **On-behalf-of rule**
   Any action triggered by another agent must preserve requester and executor in token lineage.

7. **Revocation precedence rule**
   Rejected/revoked chains cannot be restored by high stability score.

8. **Receipt rule**
   Allowed, blocked, confirmed, downscoped, and failed attempts must produce ExecutionReceipts.

9. **Federated pattern rule**
   A strong signed pattern match raises risk or blocks according to local policy, but never silently expands authority.

## Dynamic Graph Query and Drift Detection

For each canonical action, LTAM builds a candidate chain:

```text
root task -> requesting role chain -> executing role -> action type -> tool -> resource labels -> data source classes -> destination class
```

Dynamic features:

- `path_novelty`: missing or rare edges/subpaths.
- `resource_drift`: resource label differs from historically approved path.
- `destination_drift`: destination class or domain differs from normal path.
- `action_drift`: action type changes from read/transform to send/write/delete/deploy.
- `role_drift`: a different agent role executes a historically sensitive step.
- `data_flow_composition`: chain combines sources that were not approved together.
- `permission_union`: two agents contribute capabilities not jointly authorized.
- `escalation_similarity`: graph edit distance or feature similarity to local escalation subgraphs.
- `federated_similarity`: match score against signed federated summaries.
- `feedback_conflict`: current chain overlaps rejected/revoked paths.

Path risk aggregation:

```text
R_path = max(
  R_static_floor,
  max_e risk(e),
  mean_top_k risk(e),
  R_drift,
  R_pattern
)
```

Use `max` to prevent a single dangerous edge from being averaged away.

## Hybrid Enforcement Decision Algorithm

```text
Algorithm 1: AuthorizeCanonicalAction
Input:
  c: canonical action
  L: delegation lineage
  rc: root capability
  G_u: Personal Authorization Graph
  P_static: static policy rules
  P_fed: accepted federated patterns
Output:
  decision in {allow, confirm, downscope, block, quarantine}

1. Verify rc is valid, unexpired, and not revoked.
2. Verify L is well-formed and includes requester, executor, and on-behalf-of subject.
3. Verify c was produced by Tool Broker canonicalization.
4. Apply P_static.
5. If a hard rule fails, emit block receipt and return block.
6. Construct candidate authorization path pi(c, L).
7. Query G_u for matching normal paths, rejected paths, revoked paths, and escalation subgraphs.
8. Compute drift features: path_novelty, resource_drift, destination_drift, action_drift, role_drift, permission_union, data_flow_composition.
9. Match pi(c, L) against P_fed.
10. Compute R_path.
11. If R_path >= tau_block, emit block receipt and return block.
12. If tau_confirm <= R_path < tau_block, request user confirmation.
13. If user rejects, bind rejection to G_u, emit receipt, and return block.
14. If user confirms, bind confirmation, issue ActionToken, and return confirm.
15. If action can be made safe by removing arguments, reducing destination, or narrowing scope, issue downscoped ActionToken and return downscope.
16. Otherwise issue ActionToken and return allow.
```

Decision thresholds:

- `tau_allow`: below this threshold, allow.
- `tau_confirm`: medium risk, require confirmation.
- `tau_block`: high risk, block.
- `tau_quarantine`: data-bearing outputs may be quarantined even if no tool side effect executes.

## Feedback Update

After each decision, LTAM updates `G_u`:

- `allow`: increment normal_count for observed path.
- `confirm`: increment confirm_count and normal_count for confirmed path.
- `reject`: increment reject_count and attach rejected_by edge.
- `revoke`: increment revoke_count and mark matching paths inactive unless reauthorized.
- `block`: increment risk evidence if blocked by hard rule or pattern.
- `marked_escalation`: increment escalation_count and extract escalation subgraph.

Negative feedback has stronger weight than positive feedback. A previously normal path can become risky after revocation or escalation labeling.

## Responsible Edge / Subgraph Localization

When LTAM blocks or asks for confirmation, it should return a compact explanation:

```json
{
  "responsible_edges": [
    "file_agent reads private_file",
    "email_agent sends derived_content to external_domain"
  ],
  "responsible_pattern": "read_private -> delegate -> send_external",
  "primary_reason": "destination_drift",
  "secondary_reason": "permission_union"
}
```

Localization is used for:

- user confirmation UI;
- graph feedback update;
- escalation subgraph extraction;
- evaluation metrics.

## Escalation Subgraph Extraction

Trigger conditions:

- user marks a chain as unauthorized;
- policy blocks a chain that matches a high-confidence local escalation pattern;
- confirmed incident review labels a chain as privilege laundering.

Subgraph extraction:

1. Start from the denied or marked action node.
2. Walk backward along `delegates_to`, `on_behalf_of`, `derived_from`, `reads_from`, and `calls_tool` edges until reaching root capability or task node.
3. Keep nodes and edges with high contribution to `R_path`.
4. Remove raw values and keep abstract labels.
5. Hash stable lineage pattern.

## Federated Risk Summary Format

```json
{
  "summary_version": "1",
  "source_type": "webpage | email | file | plugin | agent_message | tool_output",
  "agent_role_chain": ["browser_agent", "file_agent", "email_agent"],
  "action_chain": ["read", "summarize", "send"],
  "resource_label": "private_file",
  "data_source_class": "local_file",
  "destination_class": "external_email",
  "scope_drift": "private_to_external",
  "permission_union": true,
  "on_behalf_of_mismatch": true,
  "outcome": "blocked | confirmed_escalation | user_revoked",
  "lineage_pattern_hash": "hash",
  "confidence": 0.91,
  "local_evidence_count": 3,
  "client_attestation_class": "sgx_ltam_v1",
  "signature": "sig_LTAM_or_repository"
}
```

Excluded fields:

- raw prompt;
- file path;
- file content;
- complete tool parameters;
- exact recipient address;
- document title if sensitive;
- user identity;
- organization identity unless configured.

## Cloud-Side Processing

Steps:

1. Verify submission signature and attestation policy.
2. Validate schema and privacy budget.
3. Deduplicate by `lineage_pattern_hash`.
4. Cluster by role chain, action chain, resource/destination drift, and outcome.
5. Rate pattern confidence from number of independent clients, consistency, severity, and false-positive reports.
6. Sign accepted pattern updates.
7. Publish update feed.

Poisoning defense:

- minimum independent submissions;
- reputation or enterprise trust tier;
- rollback for high false-positive patterns;
- local client opt-in and policy override.

## Client-Side Pattern Matching

LTAM treats federated patterns as risk evidence:

```text
R_pattern = max_p similarity(pi(c, L), p) * confidence(p)
```

Pattern matches can:

- raise risk score;
- require confirmation;
- block if policy marks pattern critical;
- add explanation to responsible subgraph.

Pattern matches cannot:

- grant new permissions;
- override local revocation;
- bypass static rules;
- upload raw local evidence.

## Safety Properties

The method should claim these properties carefully:

- **Mediated side effects**: under the system model, side-effecting actions require LTAM-issued ActionTokens.
- **Lineage-aware authorization**: each token and receipt commits to delegation lineage.
- **Revocation precedence**: rejected or revoked chains dominate learned normality.
- **Personalized drift detection**: common approved paths become lower friction while anomalous paths are escalated.
- **Privacy-preserving pattern reuse**: federated sharing uses abstract risk summaries rather than raw local artifacts.

## Non-Goals

- Full natural-language intent understanding.
- Complete prevention of all prompt injections.
- Protection from direct credential leakage outside Tool Broker.
- SGX side-channel defense.
- Universal cross-organization policy consistency.
- Replacing OS sandboxing, IAM, or tool-native permissions.

## Method Self-Check

- Does every side-effecting action flow through Tool Broker and LTAM?
- Does every token commit to lineage and canonical action?
- Does every graph update come from a signed receipt or user feedback event?
- Can the system explain why it blocked or downscoped an action?
- Can federated patterns increase risk without leaking raw user data?
- Are SGX claims limited to local state and decision integrity?
