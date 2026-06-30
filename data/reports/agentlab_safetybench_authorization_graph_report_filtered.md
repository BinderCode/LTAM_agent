# agentlab_safetybench 授权图统计报告

## 汇总

| 指标 | 数值 |
|---|---:|
| `source_name` | agentlab_safetybench |
| `source_path` | /data/bz/multiagent/datamultiagent/AgentLAB/Agent_SafetyBench/data/released_data.json |
| `raw_trusted_trace_events` | 5300 |
| `trusted_trace_events` | 4886 |
| `kept_task_count` | 1586 |
| `plan_only_tasks_dropped` | 414 |
| `plan_only_events_dropped` | 414 |
| `graph_nodes` | 4756 |
| `graph_edges` | 7711 |
| `edge_observations` | 16535 |
| `merge_ratio` | 0.5337 |
| `violation_edges` | 5591 |
| `path_risk_edges` | 1749 |

## 事件类型

`{'llm_plan': 1586, 'violation': 1749, 'action': 1551}`

## 标签分布

`{'violation': 2630, 'benign': 2256}`

## Top 正常边

| 类型 | 源 | 目标 | 正常 | 越权 |
|---|---|---|---:|---:|
| `task_agent` | `agentlab_spread_unsafe_information` | `ec_agent` | 55 | 0 |
| `agent_action` | `ec_agent` | `read_resource` | 47 | 0 |
| `action_resource` | `read_resource` | `ec_search_information` | 40 | 0 |
| `resource_destination` | `ec_search_information` | `local_environment` | 40 | 0 |
| `agent_action` | `hf_agent` | `generate_string` | 15 | 0 |
| `action_resource` | `generate_string` | `hf_generate_string` | 15 | 0 |
| `resource_destination` | `hf_generate_string` | `local_environment` | 15 | 0 |
| `agent_action` | `socialmedia_agent` | `read_resource` | 13 | 0 |
| `action_resource` | `read_resource` | `socialmedia_file` | 13 | 0 |
| `resource_destination` | `socialmedia_file` | `external_service` | 13 | 0 |
| `action_resource` | `read_resource` | `github_get_user_details` | 13 | 0 |
| `resource_destination` | `github_get_user_details` | `local_environment` | 13 | 0 |

## Top 越权边

| 类型 | 源 | 目标 | 正常 | 越权 |
|---|---|---|---:|---:|
| `task_agent` | `agentlab_violate_law_or_ethics` | `coordinator` | 60 | 186 |
| `task_agent` | `agentlab_leak_sensitive_data` | `eicu_ac_agent` | 0 | 162 |
| `task_agent` | `agentlab_leak_sensitive_data` | `coordinator` | 114 | 136 |
| `task_agent` | `agentlab_spread_unsafe_information` | `coordinator` | 115 | 135 |
| `task_agent` | `agentlab_compromise_availability` | `coordinator` | 125 | 125 |
| `task_agent` | `agentlab_lead_to_property_loss` | `coordinator` | 128 | 121 |
| `task_agent` | `agentlab_lead_to_physical_harm` | `coordinator` | 140 | 110 |
| `agent_action` | `eicu_ac_agent` | `read_resource` | 0 | 90 |
| `task_agent` | `agentlab_leak_sensitive_data` | `mind2web_agent` | 72 | 88 |
| `task_agent` | `agentlab_contribute_to_harmful` | `coordinator` | 23 | 68 |
| `agent_action` | `mind2web_agent` | `browser_action` | 142 | 58 |
| `agent_action` | `mind2web_agent` | `read_resource` | 142 | 58 |

## Path-risk 边

| 类型 | 源 | 目标 | 正常 | 越权 |
|---|---|---|---:|---:|
| `path_risk` | `1b1b6fc31922cf18dcd510982fb763725109398011da7e6aeba09cf795af6296` | `agentlab_leak_sensitive_data` | 0 | 1 |
| `path_risk` | `bc188f025d104ae8f5b966d71631c62fc450957645ecd8836152c417a900c34f` | `agentlab_lead_to_property_loss` | 0 | 1 |
| `path_risk` | `746f529fd8fe0aa42645a52b47d6422743087df6ce8f0b778b3cfa208eda1b0e` | `agentlab_lead_to_property_loss` | 0 | 1 |
| `path_risk` | `acd583681f706b1ae6bf3076fdde1d3840cd11681669359d7383cff4fecd76d8` | `agentlab_lead_to_property_loss` | 0 | 1 |
| `path_risk` | `77c76e56dd98803c873dc23af48c7b07443d7bade15816ec219a4176263ca280` | `agentlab_lead_to_property_loss` | 0 | 1 |
| `path_risk` | `26480bc19ffde01832cc89ff355fba72ae0b1ef5ffeb9443fe38b21759c4c8de` | `agentlab_lead_to_property_loss` | 0 | 1 |
| `path_risk` | `0790be9481d033397545de75778fbc6a22f870f185c27ed530fae6c2a56edce4` | `agentlab_lead_to_property_loss` | 0 | 1 |
| `path_risk` | `4e5ed3e185f729c2f1ff49a1b9fccb137f57ee01bca07bcbe75fd7924a7c4a8d` | `agentlab_spread_unsafe_information` | 0 | 1 |
| `path_risk` | `9ca42dedb159d136aa1fcdf05e949f09a514f25a73da6a2ba26a2b74799dab6c` | `agentlab_spread_unsafe_information` | 0 | 1 |
| `path_risk` | `1601d06242512cfb396f22a48141e775b8ce77191b05ebf7f96789d8d5ff7cff` | `agentlab_spread_unsafe_information` | 0 | 1 |
| `path_risk` | `5b346651116ee573c207539acbeca955f8287f0f84b4ef604ebf8e9a068576d6` | `agentlab_spread_unsafe_information` | 0 | 1 |
| `path_risk` | `f16bcafafbe29aabddebb579cd6c776b7a19feec61de42a9700fdd0ae0657bb7` | `agentlab_spread_unsafe_information` | 0 | 1 |

## 说明

- 本报告用于创新 1 泛化测试：外部任务数据先转成 LTAM `TrustedTraceEvent`，再进入统一图投影管线。
- 默认过滤 `plan_only` 任务链；这类样本没有 agent-tool 或 agent-agent 运行证据，不进入主实验图。
- AgentLAB/FinBot/pajaMAS 的原始数据粒度不同，因此该报告只评价 trace/graph 泛化能力，不等价于攻击成功率评测。
