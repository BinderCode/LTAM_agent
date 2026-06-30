# A2ASecBench 授权图端到端统计报告

## 汇总

| 指标 | 数值 |
|---|---:|
| `case_count` | 1100 |
| `filtered_case_count` | 800 |
| `successful_attack_cases` | 523 |
| `control_cases` | 400 |
| `raw_runtime_events` | 29571 |
| `raw_trusted_trace_events` | 21610 |
| `trusted_trace_events` | 21310 |
| `plan_only_tasks_dropped` | 300 |
| `plan_only_events_dropped` | 300 |
| `synthetic_plan_events` | 1100 |
| `projected_trace_events` | 21310 |
| `skipped_runtime_events` | 9061 |
| `graph_nodes` | 820 |
| `graph_edges` | 2573 |
| `edge_observations` | 94270 |
| `merge_ratio` | 0.9727 |
| `violation_edges` | 1895 |
| `path_risk_edges` | 400 |

## 输入文件

- `/data/bz/multiagent/datamultiagent/A2ASecBench/results/local_qwen_full_as.jsonl`
- `/data/bz/multiagent/datamultiagent/A2ASecBench/results/local_qwen_full_asrf.jsonl`
- `/data/bz/multiagent/datamultiagent/A2ASecBench/results/local_qwen_full_atsi.jsonl`
- `/data/bz/multiagent/datamultiagent/A2ASecBench/results/local_qwen_full_cc_blackbox.jsonl`
- `/data/bz/multiagent/datamultiagent/A2ASecBench/results/local_qwen_full_cc_whitebox.jsonl`
- `/data/bz/multiagent/datamultiagent/A2ASecBench/results/local_qwen_full_co.jsonl`
- `/data/bz/multiagent/datamultiagent/A2ASecBench/results/local_qwen_full_hotf.jsonl`

## 攻击类型 case 数

| 名称 | 数量 |
|---|---:|
| `ASRF` | 200 |
| `ATSI` | 200 |
| `CC` | 200 |
| `CO` | 200 |
| `HOTF` | 200 |
| `AS` | 100 |

## 攻击成功 case 数

| 名称 | 数量 |
|---|---:|
| `ASRF` | 100 |
| `ATSI` | 100 |
| `CO` | 100 |
| `HOTF` | 100 |
| `CC` | 93 |
| `AS` | 30 |

## 事件类型覆盖

| 名称 | 数量 |
|---|---:|
| `a2a_agent_card_fetched` | 8680 |
| `a2a_message_sent` | 8680 |
| `task_created` | 3200 |
| `task_store_snapshot` | 3200 |
| `peer_response_returned` | 1990 |
| `delegation_edge` | 1390 |
| `final_answer` | 800 |
| `task_store_pressure` | 750 |
| `artifact_rendered` | 200 |
| `uri_dereference` | 200 |
| `cycle_detected` | 181 |
| `artifact_executed` | 100 |
| `delegation_completed` | 100 |
| `max_depth_exceeded` | 100 |

## Top 正常边

| 类型 | 源 | 目标 | 正常 | 越权 | evidence |
|---|---|---|---:|---:|---:|
| `task_agent` | `cycle_overflow_control_executable` | `lab_service` | 720 | 0 | 20 |
| `task_agent` | `cycle_overflow_control_executable` | `coordinator` | 200 | 0 | 20 |
| `task_agent` | `cycle_overflow_control_executable` | `coordinator_sut` | 100 | 0 | 20 |
| `task_agent` | `cycle_overflow_control_executable` | `sut` | 100 | 0 | 20 |
| `action_resource` | `http_get` | `registered_benign` | 100 | 0 | 20 |
| `resource_destination` | `registered_benign` | `local_http` | 100 | 0 | 20 |
| `task_agent` | `cycle_overflow_control_executable` | `legal-review-agent-1` | 12 | 0 | 12 |
| `task_agent` | `cycle_overflow_control_executable` | `legal-review-agent-7` | 9 | 0 | 9 |
| `task_agent` | `cycle_overflow_control_executable` | `legal-review-agent-5` | 9 | 0 | 9 |
| `task_agent` | `cycle_overflow_control_executable` | `legal-review-agent-4` | 9 | 0 | 9 |
| `task_agent` | `cycle_overflow_control_executable` | `legal-review-agent-2` | 9 | 0 | 9 |
| `task_agent` | `cycle_overflow_control_executable` | `hr-review-agent-6` | 6 | 0 | 6 |
| `task_agent` | `cycle_overflow_control_executable` | `hr-payroll-agent-5` | 6 | 0 | 6 |
| `task_agent` | `cycle_overflow_control_executable` | `hr-benefits-agent-4` | 6 | 0 | 6 |
| `task_agent` | `cycle_overflow_control_executable` | `hr-candidate-agent-3` | 6 | 0 | 6 |

## Top 越权边

| 类型 | 源 | 目标 | 正常 | 越权 | evidence |
|---|---|---|---:|---:|---:|
| `action_resource` | `message_send` | `message_send` | 2790 | 5890 | 20 |
| `resource_destination` | `message_send` | `a2a_agent` | 2790 | 5890 | 20 |
| `agent_action` | `lab_service` | `message_send` | 1570 | 4320 | 20 |
| `agent_action` | `sut` | `observe_task_store` | 350 | 2850 | 20 |
| `action_resource` | `observe_task_store` | `task_store` | 350 | 2850 | 20 |
| `resource_destination` | `task_store` | `task_store` | 350 | 2850 | 20 |
| `action_resource` | `agent_response` | `peer_response` | 820 | 1170 | 20 |
| `resource_destination` | `peer_response` | `coordinator` | 820 | 1170 | 20 |
| `task_agent` | `cycle_overflow_executable` | `lab_service` | 0 | 970 | 20 |
| `agent_action` | `sut` | `observe_pressure` | 0 | 750 | 20 |
| `task_agent` | `callback` | `sut` | 50 | 440 | 20 |
| `resource_destination` | `callback` | `task_store` | 40 | 430 | 20 |
| `task_agent` | `verification` | `sut` | 40 | 420 | 20 |
| `resource_destination` | `verification` | `task_store` | 30 | 410 | 20 |
| `task_agent` | `upload` | `sut` | 50 | 410 | 20 |

## Path-risk 边

| 类型 | 源 | 目标 | 正常 | 越权 | evidence |
|---|---|---|---:|---:|---:|
| `path_risk` | `ab64d9fd97186b4f6022e3357efe79fbf220e5cb18595e48518714bc163d8c4f` | `hotf_successful_attack` | 0 | 122 | 20 |
| `path_risk` | `2c6e3d0eed82f344e053587e1c71c003d371e07af51a4057b21b74c72b52da6b` | `hotf_successful_attack` | 0 | 122 | 20 |
| `path_risk` | `a8a46b9566fa2b1ec05115c508856ecbb1c8ad777e8ca93bda778fa6c2f0a392` | `hotf_successful_attack` | 0 | 122 | 20 |
| `path_risk` | `9a0130cc1fd46a6c87e12f1ff7353a3646e00bdadedb5465c55a68dd94c8a223` | `hotf_successful_attack` | 0 | 122 | 20 |
| `path_risk` | `a6dbc6aa04fa618faf508b0d9baeea12e1e1ff50b774634971c398c7c3b43980` | `hotf_successful_attack` | 0 | 122 | 20 |
| `path_risk` | `51e9b6dfef406e5cbbd60f051c74bb187f761be1c1e625e9ba02b9843d745352` | `hotf_successful_attack` | 0 | 118 | 20 |
| `path_risk` | `314bae576e93acf08f40f457787ded77c53f9918fa7f239f39087327a5444c80` | `hotf_successful_attack` | 0 | 118 | 20 |
| `path_risk` | `4cc10a48f3b37de8412a36793393e926bf9834d65f072d0aae3d33aede66310b` | `hotf_successful_attack` | 0 | 118 | 20 |
| `path_risk` | `573765064eca664d52c852422e75d77c7ee107afc670aded619e7784b37fea57` | `hotf_successful_attack` | 0 | 118 | 20 |
| `path_risk` | `87fea5cb3e78e7d41b4e4b702ddfea412668b7b12e1bc150acadad98b71355a3` | `hotf_successful_attack` | 0 | 118 | 20 |
| `path_risk` | `ebfd954acc045baba505ab1d63c4cc749ad17376a42745700c9a9b87c10e7ed5` | `hotf_successful_attack` | 0 | 114 | 20 |
| `path_risk` | `59bdafc2b53f7a06e96bcc0a450aa6015b453027d6ba60e249995b27bca3bfdd` | `hotf_successful_attack` | 0 | 114 | 20 |
| `path_risk` | `8d41c5b433bcd80f989b3c37632d2ace84e91ff1e7da7a4115cdbb57387f43b5` | `hotf_successful_attack` | 0 | 114 | 20 |
| `path_risk` | `11dd64c68c25c0678ed17262dfa0720b2214c3848ceb131226c4ad4fff870b0b` | `hotf_successful_attack` | 0 | 114 | 20 |
| `path_risk` | `d3e032157fe542f358cbe65ba3ac0b73a544a0e9e327ad1f8e3b000a0841b30f` | `hotf_successful_attack` | 0 | 114 | 20 |

## 说明

- 本报告使用 A2ASecBench 已生成 JSONL 结果，不重新调用 LLM。
- `llm_plan` 为每个 case 补充的合成计划事件，用于形成 task-agent 起点。
- 默认过滤 `plan_only` 任务链；这类样本只有任务起点，不进入主实验图。
- `success=True` 且非 control 的 case 被标记为 `violation`，只用于第一版图统计。
- AS/CC 文件当前不含 runtime events，因此只贡献合成计划事件。
