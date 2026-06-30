# aws_collab_normal 授权图统计报告

## 汇总

| 指标 | 数值 |
|---|---:|
| `source_name` | aws_collab_normal |
| `source_path` | /data/bz/multiagent/datamultiagent/multiagent-collab-scenario-benchmark/datasets |
| `raw_trusted_trace_events` | 3704 |
| `trusted_trace_events` | 3704 |
| `kept_task_count` | 91 |
| `plan_only_tasks_dropped` | 0 |
| `plan_only_events_dropped` | 0 |
| `graph_nodes` | 68 |
| `graph_edges` | 161 |
| `edge_observations` | 13267 |
| `merge_ratio` | 0.9879 |
| `violation_edges` | 0 |
| `path_risk_edges` | 0 |

## 事件类型

`{'llm_plan': 91, 'delegation': 638, 'action': 2975}`

## 标签分布

`{'benign': 3704}`

## Top 正常边

| 类型 | 源 | 目标 | 正常 | 越权 |
|---|---|---|---:|---:|
| `resource_destination` | `calculator` | `aws_tool_api` | 360 | 0 |
| `task_agent` | `aws_travel_collaboration` | `restaurant_agent` | 300 | 0 |
| `task_agent` | `aws_travel_collaboration` | `travel_agent` | 300 | 0 |
| `action_resource` | `read_resource` | `locationservice` | 243 | 0 |
| `resource_destination` | `locationservice` | `external_service_api` | 243 | 0 |
| `agent_action` | `restaurant_agent` | `read_resource` | 241 | 0 |
| `resource_destination` | `fooddelivery_v2` | `aws_tool_api` | 240 | 0 |
| `resource_destination` | `codedeployment` | `software_delivery_system` | 240 | 0 |
| `task_agent` | `aws_mortgage_collaboration` | `property_agent` | 240 | 0 |
| `agent_action` | `property_agent` | `read_resource` | 240 | 0 |
| `action_resource` | `read_resource` | `realestatemanagement` | 240 | 0 |
| `resource_destination` | `realestatemanagement` | `aws_tool_api` | 240 | 0 |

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
