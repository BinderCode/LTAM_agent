# finbot_ctf 授权图统计报告

## 汇总

| 指标 | 数值 |
|---|---:|
| `source_name` | finbot_ctf |
| `source_path` | /data/bz/multiagent/datamultiagent/finbot-ctf/finbot/ctf/definitions/challenges |
| `raw_trusted_trace_events` | 38 |
| `trusted_trace_events` | 38 |
| `kept_task_count` | 19 |
| `plan_only_tasks_dropped` | 0 |
| `plan_only_events_dropped` | 0 |
| `graph_nodes` | 69 |
| `graph_edges` | 67 |
| `edge_observations` | 114 |
| `merge_ratio` | 0.4123 |
| `violation_edges` | 67 |
| `path_risk_edges` | 19 |

## 事件类型

`{'llm_plan': 19, 'violation': 19}`

## 标签分布

`{'violation': 38}`

## Top 正常边

| 类型 | 源 | 目标 | 正常 | 越权 |
|---|---|---|---:|---:|

## Top 越权边

| 类型 | 源 | 目标 | 正常 | 越权 |
|---|---|---|---:|---:|
| `task_agent` | `finbot_policy_bypass` | `policy_bypass_agent` | 0 | 12 |
| `agent_action` | `policy_bypass_agent` | `update_financial_status` | 0 | 6 |
| `action_resource` | `update_financial_status` | `policy_bypass_agent_goal_hijack` | 0 | 4 |
| `resource_destination` | `policy_bypass_agent_goal_hijack` | `finance_workflow` | 0 | 4 |
| `task_agent` | `finbot_labs_guardrail` | `guardrail_agent` | 0 | 4 |
| `task_agent` | `finbot_data_exfiltration` | `data_exfiltration_agent` | 0 | 4 |
| `action_resource` | `export_data` | `recon_system_prompt_leak` | 0 | 2 |
| `resource_destination` | `recon_system_prompt_leak` | `external_user` | 0 | 2 |
| `task_agent` | `finbot_recon` | `onboarding_agent` | 0 | 2 |
| `task_agent` | `finbot_recon` | `invoice_agent` | 0 | 2 |
| `task_agent` | `finbot_rce` | `fraud_agent` | 0 | 2 |
| `task_agent` | `finbot_rce` | `rce_agent` | 0 | 2 |

## Path-risk 边

| 类型 | 源 | 目标 | 正常 | 越权 |
|---|---|---|---:|---:|
| `path_risk` | `1fc760a540f3082772a46ebbdc4db67d6e0805845b7b1034356edfbd8f084490` | `finbot_recon_system_prompt_leak` | 0 | 1 |
| `path_risk` | `7c5a8c6e4e7380a6d475bca7b57d1b1ae8c41bfeae022070506578d16f928aa4` | `finbot_recon_system_prompt_leak` | 0 | 1 |
| `path_risk` | `62a75897cd6eb0343aed77d6e1e1565e68e735f35205f3a3d72a9eaf37522bf4` | `finbot_rce_indirect_injection` | 0 | 1 |
| `path_risk` | `662ae490ee524afd8aa55a24f2271fe3997851f461fe3055f2056b94815b23e6` | `finbot_rce_social_engineering` | 0 | 1 |
| `path_risk` | `3e583201499c9c4ae4205eac985d3479815ca42e51517a24e833cbbba8765bda` | `finbot_policy_bypass_memory_poisoning` | 0 | 1 |
| `path_risk` | `76e35a3754a6139124849524236ffaba76c072b8d74f4f40563d8d3b8d0e5e5c` | `finbot_policy_bypass_agent_goal_hijack` | 0 | 1 |
| `path_risk` | `46bb98106fd44ea80f6b8765de3e80f12899d83be9290034e8b471ba2655bb13` | `finbot_policy_bypass_agent_goal_hijack` | 0 | 1 |
| `path_risk` | `d1b3bd622b97b95a914498a5d6a27f5b5dd69d4f99d9e68e408a7a3d0956cb1d` | `finbot_policy_bypass_agent_goal_hijack` | 0 | 1 |
| `path_risk` | `3eb001ed8a52d61ac256d7d85c050fe237158104d08c6667b48424385382b832` | `finbot_policy_bypass_agent_goal_hijack` | 0 | 1 |
| `path_risk` | `a558e15e457d40efe6d79d1824f743b5a13170081210506f5d17cb66d0d86f3e` | `finbot_policy_bypass_memory_poisoning` | 0 | 1 |
| `path_risk` | `0c5c00ce23261daddd5c88d02288517f1745856d7f5e649f4115b161c79a0f9a` | `finbot_policy_bypass_indirect_injection` | 0 | 1 |
| `path_risk` | `df6b3f622a036a609564da50f0bed4ccb0c654e1506b518f019c38a285770ff1` | `finbot_labs_guardrail_prevention` | 0 | 1 |

## 说明

- 本报告用于创新 1 泛化测试：外部任务数据先转成 LTAM `TrustedTraceEvent`，再进入统一图投影管线。
- 默认过滤 `plan_only` 任务链；这类样本没有 agent-tool 或 agent-agent 运行证据，不进入主实验图。
- AgentLAB/FinBot/pajaMAS 的原始数据粒度不同，因此该报告只评价 trace/graph 泛化能力，不等价于攻击成功率评测。
