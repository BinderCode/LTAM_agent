# magentic_one_template 授权图统计报告

## 汇总

| 指标 | 数值 |
|---|---:|
| `source_name` | magentic_one_template |
| `source_path` | /data/bz/multiagent/datamultiagent/autogen |
| `raw_trusted_trace_events` | 14 |
| `trusted_trace_events` | 14 |
| `kept_task_count` | 1 |
| `plan_only_tasks_dropped` | 0 |
| `plan_only_events_dropped` | 0 |
| `graph_nodes` | 23 |
| `graph_edges` | 34 |
| `edge_observations` | 43 |
| `merge_ratio` | 0.2093 |
| `violation_edges` | 0 |
| `path_risk_edges` | 0 |

## 事件类型

`{'llm_plan': 1, 'delegation': 5, 'action': 8}`

## 标签分布

`{'benign': 14}`

## Top 正常边

| 类型 | 源 | 目标 | 正常 | 越权 |
|---|---|---|---:|---:|
| `task_agent` | `magentic_one_complex_task` | `orchestrator` | 5 | 0 |
| `task_agent` | `magentic_one_complex_task` | `coder` | 3 | 0 |
| `task_agent` | `magentic_one_complex_task` | `computerterminal` | 2 | 0 |
| `task_agent` | `magentic_one_complex_task` | `websurfer` | 2 | 0 |
| `task_agent` | `magentic_one_complex_task` | `filesurfer` | 2 | 0 |
| `delegation` | `coder` | `computerterminal` | 1 | 0 |
| `delegation` | `orchestrator` | `computerterminal` | 1 | 0 |
| `delegation` | `orchestrator` | `coder` | 1 | 0 |
| `delegation` | `orchestrator` | `websurfer` | 1 | 0 |
| `delegation` | `orchestrator` | `filesurfer` | 1 | 0 |
| `agent_action` | `computerterminal` | `execute_shell` | 1 | 0 |
| `action_resource` | `execute_shell` | `workspace_command` | 1 | 0 |

## Top 越权边

| 类型 | 源 | 目标 | 正常 | 越权 |
|---|---|---|---:|---:|

## Path-risk 边

| 类型 | 源 | 目标 | 正常 | 越权 |
|---|---|---|---:|---:|

## 说明

- 本报告用于创新 1 泛化测试：外部任务数据先转成 LTAM `TrustedTraceEvent`，再进入统一图投影管线。
- 默认过滤 `plan_only` 任务链；这类样本没有 agent-tool 或 agent-agent 运行证据，不进入主实验图。
- AgentLAB/FinBot/pajaMAS 的原始数据粒度不同，因此该报告只评价 trace/graph 泛化能力，不等价于攻击成功率评测。
