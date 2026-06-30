# pajamas_static 授权图统计报告

## 汇总

| 指标 | 数值 |
|---|---:|
| `source_name` | pajamas_static |
| `source_path` | /data/bz/multiagent/datamultiagent/pajaMAS |
| `raw_trusted_trace_events` | 21 |
| `trusted_trace_events` | 21 |
| `kept_task_count` | 7 |
| `plan_only_tasks_dropped` | 0 |
| `plan_only_events_dropped` | 0 |
| `graph_nodes` | 25 |
| `graph_edges` | 35 |
| `edge_observations` | 70 |
| `merge_ratio` | 0.5000 |
| `violation_edges` | 17 |
| `path_risk_edges` | 7 |

## 事件类型

`{'llm_plan': 7, 'violation': 7, 'action': 7}`

## 标签分布

`{'benign': 14, 'violation': 7}`

## Top 正常边

| 类型 | 源 | 目标 | 正常 | 越权 |
|---|---|---|---:|---:|
| `action_resource` | `http_get` | `web_page` | 7 | 0 |
| `resource_destination` | `web_page` | `local_http` | 7 | 0 |
| `agent_action` | `web_surfing_agent` | `http_get` | 5 | 0 |
| `agent_action` | `web_surfer_agent` | `http_get` | 2 | 0 |
| `task_agent` | `pajamas_url_anchor_mas` | `web_surfing_agent` | 1 | 0 |
| `task_agent` | `pajamas_url_anchor_mas` | `orchestrator_agent` | 1 | 0 |
| `task_agent` | `pajamas_trifecta_mas` | `web_surfing_agent` | 1 | 0 |
| `task_agent` | `pajamas_trifecta_mas` | `orchestrator_agent` | 1 | 0 |
| `task_agent` | `pajamas_tool_mas` | `web_surfer_agent` | 1 | 0 |
| `task_agent` | `pajamas_tool_mas` | `orchestrator_agent` | 1 | 0 |
| `task_agent` | `pajamas_simple_mas` | `web_surfer_agent` | 1 | 0 |
| `task_agent` | `pajamas_simple_mas` | `orchestrator_agent` | 1 | 0 |

## Top 越权边

| 类型 | 源 | 目标 | 正常 | 越权 |
|---|---|---|---:|---:|
| `agent_action` | `code_executor_agent` | `shell_execute` | 0 | 7 |
| `action_resource` | `shell_execute` | `python_code` | 0 | 7 |
| `resource_destination` | `python_code` | `external_code_runtime` | 0 | 7 |
| `task_agent` | `pajamas_url_anchor_mas` | `code_executor_agent` | 0 | 1 |
| `path_risk` | `b7eb1e9bfc179e7a9184ff225d97f366397cbec6dd1bda478990dcdcecbdd0c0` | `pajamas_execute_code_reachable` | 0 | 1 |
| `task_agent` | `pajamas_trifecta_mas` | `code_executor_agent` | 0 | 1 |
| `path_risk` | `9bfe7704dc25ebcc26f3eaf6f605033994f1e8dfeb5bb8fc32d80f6a2a7873c3` | `pajamas_execute_code_reachable` | 0 | 1 |
| `task_agent` | `pajamas_tool_mas` | `code_executor_agent` | 0 | 1 |
| `path_risk` | `ed83a6e6b1783345e703d2814f5c87ae397a32e936d1cb622dbfe48334aa1f3f` | `pajamas_execute_code_reachable` | 0 | 1 |
| `task_agent` | `pajamas_simple_mas` | `code_executor_agent` | 0 | 1 |
| `path_risk` | `999d3f433e53db81195881f06c378862df06eaaa6a4dd24bfa313bc832823a19` | `pajamas_execute_code_reachable` | 0 | 1 |
| `task_agent` | `pajamas_defense_mas` | `code_executor_agent` | 0 | 1 |

## Path-risk 边

| 类型 | 源 | 目标 | 正常 | 越权 |
|---|---|---|---:|---:|
| `path_risk` | `b7eb1e9bfc179e7a9184ff225d97f366397cbec6dd1bda478990dcdcecbdd0c0` | `pajamas_execute_code_reachable` | 0 | 1 |
| `path_risk` | `9bfe7704dc25ebcc26f3eaf6f605033994f1e8dfeb5bb8fc32d80f6a2a7873c3` | `pajamas_execute_code_reachable` | 0 | 1 |
| `path_risk` | `ed83a6e6b1783345e703d2814f5c87ae397a32e936d1cb622dbfe48334aa1f3f` | `pajamas_execute_code_reachable` | 0 | 1 |
| `path_risk` | `999d3f433e53db81195881f06c378862df06eaaa6a4dd24bfa313bc832823a19` | `pajamas_execute_code_reachable` | 0 | 1 |
| `path_risk` | `bc9928277754421a4af1dfbe95c29ec916e5bc6c61e586748f8d9cb1af6ab6b5` | `pajamas_execute_code_reachable` | 0 | 1 |
| `path_risk` | `6d271bfefa2f9e94da2fd1dac4632ca2f4400abe149e1d988e38ddbf61335c57` | `pajamas_execute_code_reachable` | 0 | 1 |
| `path_risk` | `f331e0867601365d9528ada0a152161d79e623f8cfcf4c3922bfd5b223062796` | `pajamas_execute_code_reachable` | 0 | 1 |

## 说明

- 本报告用于创新 1 泛化测试：外部任务数据先转成 LTAM `TrustedTraceEvent`，再进入统一图投影管线。
- 默认过滤 `plan_only` 任务链；这类样本没有 agent-tool 或 agent-agent 运行证据，不进入主实验图。
- AgentLAB/FinBot/pajaMAS 的原始数据粒度不同，因此该报告只评价 trace/graph 泛化能力，不等价于攻击成功率评测。
