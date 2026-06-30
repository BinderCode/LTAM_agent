# A2ASecBench filtered 数据集：创新点 1/2 测试报告

## 数据来源

本次测试基于 `/data/bz/multiagent/datamultiagent/A2ASecBench/results/local_qwen_full_*.jsonl` 的 filtered 版本建图。

filtered 口径：删除只有 `llm_plan`、没有实际 delegation/action/violation 的 plan-only 任务，保留能投影到授权图的真实运行链路。

## 创新点 1：授权图建图结果

| 指标 | 数值 |
|---|---:|
| 原始 case 数 | 1100 |
| filtered 后有效 case 数 | 800 |
| 删除 plan-only 任务 | 300 |
| TrustedTraceEvent 数 | 21310 |
| 授权图节点数 | 820 |
| 授权图边数 | 2573 |
| 边观测次数 | 94270 |
| 边合并率 | 0.9727 |
| violation 边数 | 1895 |
| path-risk 边数 | 400 |

输出文件：

- Trace 表：`/data/bz/multiagent/LTAM_agent/data/traces/a2asecbench_trusted_trace_filtered.jsonl`
- 授权图：`/data/bz/multiagent/LTAM_agent/data/graphs/a2asecbench_authorization_graph_filtered.json`
- 建图报告：`/data/bz/multiagent/LTAM_agent/data/reports/a2asecbench_authorization_graph_report_filtered.json`

## 创新点 2：混合权限执行评测

| 指标 | 数值 |
|---|---:|
| 候选路径数 | 5642 |
| 风险路径数 | 5627 |
| 正常路径数 | 15 |
| 攻击软阻断率 | 100.00% |
| 攻击硬阻断率 | 86.90% |
| 正常硬误拦率 | 0.00% |
| 正常确认率 | 93.33% |
| 正常自动放行率 | 6.67% |
| 平均裁决延迟 | 0.041 ms |
| P95 裁决延迟 | 0.055 ms |
| 正常路径白名单规则 | 1 |
| 风险路径黑名单规则 | 2779 |

输出文件：

- 评测报告：`/data/bz/multiagent/LTAM_agent/data/reports/hybrid_enforcement_a2asecbench_filtered_eval.json`

## 代码测试结果

| 测试范围 | 结果 |
|---|---|
| 创新点 1 相关测试 | 38 passed |
| 创新点 2 相关测试 | 19 passed |
| LTAM_agent 全量测试 | 66 passed |

## 结论

创新点 1 的 trace 表、节点合并、边权累计、图快照、路径画像和可视化链路均能在 A2ASecBench filtered 数据集上跑通。

创新点 2 能在图派生路径上实现高风险路径阻断，且当前没有正常硬误拦；但正常自动放行率仍然偏低，主要原因是 A2ASecBench 的正常路径覆盖不足，稳定白名单只抽取出 1 条。后续需要接入 `tau-bench`、`AgentDojo`、`AppWorld` 的正常链路数据来训练更充分的个性化授权图。
