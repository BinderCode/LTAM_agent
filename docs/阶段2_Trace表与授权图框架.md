# 阶段 2：Trace 表与最小授权图框架

本阶段先实现 **静态 trace 表 + 最小可合并授权图**，暂时不做复杂反馈、时间衰减、GNN 或联邦学习。

## 1. 编程思路

第一版采用两层结构：

1. `trusted_trace_events`：保存每一次具体行为的可信证据，不合并。
2. `PersonalAuthorizationGraph`：从 trace 中抽象出低基数语义节点和带权边，用于合并、统计和后续防御。

核心原则：

- 具体、一次性、不确定的字段先放 trace 表。
- 图节点只放稳定语义字段。
- 图边保存统计权重和 `evidence_refs`，用于回查 trace。

## 1.1 分步实现策略

阶段 2 必须按“小步实现、小步验证”推进，不一次性实现完整图系统。

| 子阶段 | 实现内容 | 验证目标 | 暂不实现 |
|---|---|---|---|
| 2.1 Trace 表 schema | `trusted_trace_schema.py` | 能表达一条 delegation/action/violation trace；字段不进入图 key 的边界清楚 | JSONL 存储、图投影 |
| 2.2 Trace 表存储 | `trusted_trace_store.py` | 能 append/read/query trace；event_id 可回查 | 图节点、图边、权重 |
| 2.3 节点 key 规范化 | `node_key.py` | 同类 task/agent/action/resource/destination 能合并；高基数字段不进 key | 图存储、路径查询 |
| 2.4 图 schema | `graph_schema.py` | 能定义最小节点、边、边权和 evidence refs | 图更新算法 |
| 2.5 内存图 | `authorization_graph.py` | 相同 edge_key 会合并，权重会累计 | 文件持久化、复杂查询 |
| 2.6 Trace 投影图 | `trace_to_graph.py` | trace 能投影成最小图；A2ASecBench 可生成图统计 | 风险分数、时间衰减 |
| 2.7 图快照存储 | `graph_store.py` | 能保存/加载图快照 | rollback、防篡改 |
| 2.8 基础查询 | `graph_query.py` | 能查 top normal edges、violation edges、path-risk edges、evidence refs | 漂移检测、降权 |
| 2.9 可视化接入 | `visualization/` | 能把图快照画成 DOT/SVG/HTML | 交互式审计系统 |

每个子阶段完成后必须补对应测试，测试通过后再进入下一步。

## 2. Trace 表字段

Trace 表保存具体证据：

| 字段 | 作用 |
|---|---|
| `event_id` | trace 唯一 ID |
| `user_id` | 用户图隔离 |
| `task_id` | 具体任务实例 |
| `task_type` | 可投影到图节点 |
| `agent_id` | 精确追责 |
| `agent_role` | 可投影到图节点 |
| `event_type` | delegation / action / feedback / violation |
| `parent_event_id` | 事件链路 |
| `parent_token_id` | token lineage |
| `token_id` | ActionToken 或 DelegationToken |
| `receipt_id` | ExecutionReceipt |
| `branch_id` | 委托分支 |
| `target_agent_id` | delegation 目标 agent 实例 |
| `target_agent_role` | delegation 目标 agent 角色，可投影到图节点 |
| `action_type` | 可投影到图节点 |
| `resource_label` | 可投影到图节点 |
| `resource_selector_hash` | 具体资源证据，不进节点 |
| `destination_class` | 可投影到图节点 |
| `params_hash` | 参数证据，不进节点 |
| `scope` | 授权范围证据 |
| `decision` | ALLOW / CONFIRM / DENY |
| `result_hash` | 执行结果证据 |
| `lineage_hash` | 链路完整性证据 |
| `policy_hash` | 策略版本 |
| `signature` | TEE 签名 |
| `timestamp` | 时间 |
| `label` | benign / risky / violation |

## 3. 图节点

第一版只保留这些节点：

| 节点类型 | 合并 key |
|---|---|
| `task_type` | `task_family + domain + difficulty` |
| `agent_role` | `role_name + permission_tier + trust_domain` |
| `action_type` | `canonical_action_type` |
| `resource_label` | `resource_category + sensitivity_level` |
| `destination_class` | `destination_type + trust_domain` |
| `risk_event` | `risk_family + outcome` |

第一版暂不把 `data_source` 和 `feedback` 放进图节点，先保留在 trace 表，避免节点过多。

## 4. 图边

第一版只保留这些边：

| 边类型 | 方向 | 含义 |
|---|---|---|
| `task_agent` | `task_type -> agent_role` | 某类任务由某类 agent 参与 |
| `delegation` | `agent_role -> agent_role` | agent-agent 委托 |
| `agent_action` | `agent_role -> action_type` | agent 执行动作 |
| `action_resource` | `action_type -> resource_label` | 动作作用于资源 |
| `resource_destination` | `resource_label -> destination_class` | 资源流向目标域 |
| `path_risk` | `path_hash -> risk_event` | 明确攻击路径绑定风险 |

## 5. 边权

第一版边权只保留：

| 权重 | 含义 |
|---|---|
| `normal_count` | 正常次数 |
| `violation_count` | 越权次数 |
| `last_seen_ts` | 最近出现 |
| `evidence_refs` | 回 trace 表查证据 |

暂不实现 `confirm_count`、`deny_count`、`revoke_count`、`recency_weight`、`stability_score`、`risk_score`。这些在第一版图跑通后再加入。

## 6. 文件规划

| 文件 | 作用 |
|---|---|
| `trusted_trace_schema.py` | 定义 trace 表记录结构。 |
| `trusted_trace_store.py` | 负责 trace 表追加、读取和查询。 |
| `node_key.py` | 将 trace 字段规范化成可合并节点 key。 |
| `graph_schema.py` | 定义图节点、边、边权结构。 |
| `authorization_graph.py` | 维护内存图。 |
| `trace_to_graph.py` | 将 trace 投影成节点和边，并更新边权。第一版已实现 `llm_plan`、`delegation`、`action`、`violation`。 |
| `graph_store.py` | 保存和读取图快照。第一版使用 JSON，已校验节点/边 key 一致性。 |
| `graph_query.py` | 查询稳定正常边、越权边、path-risk 边和 evidence refs。第一版只读，不做裁决。 |
| `downgrade.py` | 后续阶段实现链路级降权，阶段 2 第一轮不实现。 |

## 6.1 阶段 2 第一轮只实现哪些文件

第一轮已完成：

1. `trusted_trace_schema.py`
2. `trusted_trace_store.py`
3. `node_key.py`
4. `graph_schema.py`
5. `authorization_graph.py`
6. `trace_to_graph.py`
7. `graph_store.py`
8. `graph_query.py`
9. `visualization/`

第一轮验证：

- `tests/test_trusted_trace_store.py`
- `tests/test_node_key.py`
- `tests/test_authorization_graph.py`
- `tests/test_personal_authorization_graph.py`
- `tests/test_trace_to_graph.py`
- `tests/test_graph_store.py`
- `tests/test_graph_query.py`
- `tests/test_visualization.py`
- 当前阶段 2 结果：33 passed。

真实 A2ASecBench trace 端到端验证：

- 脚本：`scripts/build_authorization_graph.py`
- 输入：`local_qwen_full_as/asrf/atsi/cc_blackbox/cc_whitebox/co/hotf.jsonl`
- 输出 trace：`data/traces/a2asecbench_trusted_trace.jsonl`
- 输出图快照：`data/graphs/a2asecbench_authorization_graph.json`
- 输出报告：`data/reports/a2asecbench_authorization_graph_report.md`
- 结果：1100 个 case、29571 个原始 runtime event、21610 条 TrustedTraceEvent、822 个图节点、2575 条图边、94570 次边观测、合并率 0.9728、1897 条越权边、400 条 path-risk 边。

真实图可视化输出：

- Mixed 视图：`data/reports/figures/authorization_graph_mixed.svg`
- Violation 视图：`data/reports/figures/authorization_graph_violation.svg`
- Path-risk 视图：`data/reports/figures/authorization_graph_path_risk.svg`
- 每个视图同时输出 `.dot` 和 `.html` 文件。

暂缓：

- `downgrade.py`
- 复杂反馈建模
- 时间衰减
- `stability_score`
- `risk_score`
- 可交互 HTML

## 7. 可视化隔离

阶段 2 只负责产出 trace 表和授权图快照，不负责绘图。图可视化由公共展示层完成：

| 文件 | 作用 |
|---|---|
| `src/ltam/visualization/graph_export.py` | 将授权图快照转换为展示结构。 |
| `src/ltam/visualization/graphviz_renderer.py` | 输出 DOT/SVG。 |
| `src/ltam/visualization/html_renderer.py` | 输出交互式 HTML。 |
| `src/ltam/visualization/style.py` | 定义可视化样式。 |
| `scripts/render_authorization_graph.py` | 命令行入口。 |

原则：可视化只消费图快照和 evidence 引用，不修改 trace、不更新图、不执行安全裁决。
