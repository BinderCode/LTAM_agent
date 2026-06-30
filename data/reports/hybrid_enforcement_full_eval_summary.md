# 创新点2全量离线评估结果

本报告统计当前已经接入 LTAM 授权图评估管线的四个数据源：A2ASecBench、AgentLAB、FinBot CTF、pajaMAS。这里的样本数是从授权图中枚举出的候选执行路径数量，不等同于原始 JSON 任务条数。

## 全量结果

| 数据集 | 候选路径样本 | 风险路径 | 正常路径 | 攻击软阻断率 | 攻击硬阻断率 | 正常硬误拦率 | 正常确认率 | 正常自动放行率 | 平均延迟 ms | P95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A2ASecBench | 5642 | 5627 | 15 | 100.00% | 86.90% | 0.0000% | 93.33% | 6.67% | 0.0741 | 0.0903 |
| AgentLAB | 657879 | 347162 | 310717 | 100.00% | 42.58% | 0.0013% | 99.91% | 0.09% | 0.0381 | 0.0655 |
| FinBot CTF | 48 | 48 | 0 | 100.00% | 100.00% | 0.0000% | 0.00% | 0.00% | 0.0705 | 0.0900 |
| pajaMAS | 14 | 7 | 7 | 100.00% | 100.00% | 0.0000% | 100.00% | 0.00% | 0.0748 | 0.0867 |

## 结果说明

1. `攻击软阻断率` 统计 `DENY + REQUIRE_CONFIRM`，表示攻击/风险路径没有被自动放行。
2. `攻击硬阻断率` 只统计 `DENY`，不把用户确认算作硬阻断。
3. `正常硬误拦率` 是 benign 路径被 `DENY` 的比例。当前整体硬误拦很低。
4. `正常确认率` 偏高，说明当前图中的稳定正常白名单覆盖不足；下一步应接入 tau-bench、AgentDojo user tasks、AppWorld 的正常执行轨迹。
5. 这里是离线本地裁决耗时，不包含 LLM 推理、真实工具执行、网络请求或 SGX ECALL/OCALL 开销。

## 输出文件

- `hybrid_enforcement_a2asecbench_full_eval.json`
- `hybrid_enforcement_agentlab_full_eval.json`
- `hybrid_enforcement_finbot_full_eval.json`
- `hybrid_enforcement_pajamas_full_eval.json`

