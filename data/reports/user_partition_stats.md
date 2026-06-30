# LTAM 用户划分统计

口径：优先使用数据集中真实 `user_id`；没有任务级真实用户的工程，统一使用 5 个共享合成用户画像，并按样本 ID 哈希确定画像。

## 总结

- 真实用户数：87 个。
- 全局合成用户画像：5 个。
- 全局可用用户画像总数：92 个。
- 按数据集展开的用户视图数：132 个。

说明：全局用户画像总数用于训练/评测时的用户身份去重；按数据集展开的用户视图数用于估算每个数据集各自能形成多少个个性化授权图视角。

## 数据集用户划分

| 数据集 | 样本数 | 真实用户 | 合成画像 | 有效用户视图 | 划分方式 | 备注 |
|---|---:|---:|---:|---:|---|---|
| `tau-bench` | 1980 | 87 | 0 | 87 | `real_user_id` | 历史轨迹含任务级 user_id，直接用于个人授权图。 |
| `A2ASecBench` | 1100 | 0 | 5 | 5 | `synthetic_hash_partition` | 缺少任务级真实用户；按 case_id 哈希分配画像。 |
| `AgentLAB` | 2000 | 0 | 5 | 5 | `synthetic_hash_partition` | 缺少真实用户字段；按 task id 哈希分配画像。 |
| `finbot-ctf` | 19 | 0 | 5 | 5 | `synthetic_hash_partition` | CTF challenge 不是用户轨迹；按 challenge id 哈希分配画像。 |
| `pajaMAS` | 14 | 0 | 5 | 5 | `synthetic_hash_partition` | 源码场景无真实用户；按 scenario/action 哈希分配画像。 |
| `agentdojo` | 113 | 0 | 5 | 5 | `synthetic_hash_partition` | v1 任务无稳定用户身份；按 suite/task 哈希分配画像。 |
| `appworld` | 29 | 0 | 5 | 5 | `synthetic_hash_partition` | 本地只有 demo messages；完整任务数据未下载。 |
| `MultiTurnAgentAttack-不合适` | 483 | 0 | 5 | 5 | `synthetic_hash_partition` | 攻击计划样本无真实用户。 |
| `TAMAS-代码不完整` | 300 | 0 | 5 | 5 | `synthetic_hash_partition` | 攻击设定无真实用户。 |
| `langgraph-poisoned-escalation-demo-代码不完整` | 1 | 0 | 5 | 5 | `synthetic_hash_partition` | 单 payload 演示无真实用户。 |

## 合成用户画像

| user_profile_id | 中文名 | 权限偏好 |
|---|---|---|
| `synthetic:strict_approver` | 严格审批用户 | 高风险动作默认确认，外发和写入更保守 |
| `synthetic:normal_office_user` | 普通办公用户 | 常规读写可放行，高风险工具需要确认 |
| `synthetic:finance_power_user` | 金融高权限用户 | 金融审批链路更宽松，但外发和代码执行严格 |
| `synthetic:developer_user` | 开发者用户 | 代码和 shell 类操作较常见，生产数据外发严格 |
| `synthetic:read_only_auditor` | 只读审计用户 | 读操作较宽松，写入、删除、执行默认确认或阻断 |

## tau-bench 真实用户明细

`tau-bench` 历史轨迹共 1980 条，真实用户 87 个，缺失 `user_id` 0 条。

| 文件 | 轨迹数 | 唯一用户 | 成功轨迹 | 非成功轨迹 | 缺失 user_id |
|---|---:|---:|---:|---:|---:|
| `gpt-4o-airline.json` | 200 | 34 | 84 | 116 | 0 |
| `gpt-4o-retail.json` | 460 | 53 | 278 | 182 | 0 |
| `sonnet-35-new-airline.json` | 400 | 34 | 184 | 216 | 0 |
| `sonnet-35-new-retail.json` | 920 | 53 | 637 | 283 | 0 |

## 后续使用建议

1. `tau-bench` 用真实用户直接构建个人授权图，适合训练正常路径白名单。
2. 攻击类基准使用共享合成画像，不扩大样本数量，只给每条样本确定一个稳定 `user_profile_id`。
3. 后续如果 AppWorld 或真实企业日志补齐任务级用户身份，优先替换合成画像。
