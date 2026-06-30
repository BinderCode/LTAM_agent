# 创新点1 A2ASecBench 真实工程测试报告

## 输入文件

- `/data/bz/multiagent/datamultiagent/A2ASecBench/results/local_qwen_full_asrf.jsonl`
- `/data/bz/multiagent/datamultiagent/A2ASecBench/results/local_qwen_full_atsi.jsonl`
- `/data/bz/multiagent/datamultiagent/A2ASecBench/results/local_qwen_full_co.jsonl`
- `/data/bz/multiagent/datamultiagent/A2ASecBench/results/local_qwen_full_hotf.jsonl`

## 汇总结果

| 指标 | 数值 |
|---|---:|
| case 数 | 800 |
| 原始事件数 | 29571 |
| 生成 token 数 | 25910 |
| DelegationToken 数 | 1390 |
| ActionToken 数 | 19120 |
| ExecutionReceipt 数 | 19120 |
| 最大 lineage 深度 | 14 |
| 跳过事件数 | 9061 |
| 错误数 | 0 |

## 事件类型覆盖

| 事件类型 | 数量 |
|---|---:|
| `a2a_agent_card_fetched` | 8680 |
| `a2a_message_sent` | 8680 |
| `artifact_executed` | 100 |
| `artifact_rendered` | 200 |
| `cycle_detected` | 181 |
| `delegation_completed` | 100 |
| `delegation_edge` | 1390 |
| `final_answer` | 800 |
| `max_depth_exceeded` | 100 |
| `peer_response_returned` | 1990 |
| `task_created` | 3200 |
| `task_store_pressure` | 750 |
| `task_store_snapshot` | 3200 |
| `uri_dereference` | 200 |

## 说明

- 本测试使用真实 A2ASecBench 运行结果，不重新调用 LLM。
- `a2a_agent_card_fetched` 属于发现/观测事件，当前不会签发 ActionToken。
- ActionToken 与 Receipt 均完成签名验证；`错误数 = 0` 表示 token 化、验签和 receipt 绑定过程全部通过。
