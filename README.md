# LTAM_agent

`LTAM_agent` 是一个端侧多 Agent 安全防御原型工程，不依赖也不修改旧的 `TEE_agent` 目录。

LTAM 表示 **Local TEE Action Monitor**，即部署在本地 agent 端的可信动作监控器。当前工程按三个论文创新点隔离实现：

1. **创新点 1：SGX 保护的带权个性化授权图**  
   目录：`src/ltam/innovation_1_personal_authorization_graph/`  
   作用：将 ActionToken lineage、ExecutionReceipt、用户反馈和越权事件沉淀为本地可信带权多关系图。

2. **创新点 2：静态规则与动态授权图结合的跨 Agent 权限洗白防御**  
   目录：`src/ltam/innovation_2_hybrid_enforcement/`  
   作用：在真实副作用动作执行前，结合硬规则、授权图、漂移检测和跨 agent 数据流检测进行裁决。

3. **创新点 3：越权子图抽象与联邦攻击模式复用**  
   目录：`src/ltam/innovation_3_federated_attack_patterns/`  
   作用：从本地越权链路抽象隐私保护风险摘要，并接收云端签名分发的攻击模式更新。

公共支撑模块：

- `src/ltam/shared/runtime/`：模拟 SGX runtime、签名、存储和 attestation。
- `src/ltam/broker/`：canonical action 与 Tool Broker 边界。
- `src/ltam/visualization/`：授权图、token lineage 和攻击子图的展示层。
- `src/ltam/adapters/`：A2ASecBench、pajaMAS、AgentLAB、FinBot CTF 等外部工程适配层。

当前状态：

- `innovation_1_personal_authorization_graph/actiontoken/` 已完成最小实现。
- 已在 A2ASecBench 真实运行结果上验证 ActionToken、DelegationToken 和 ExecutionReceipt 的签发、验签、绑定和 lineage 重建。
- `innovation_1_personal_authorization_graph/` 阶段 2 已完成：trace schema、trace store、node key、graph schema、内存图合并与边权累计、trace 到图的最小投影、图快照存储、基础查询和 DOT/SVG/HTML 可视化。
- 已用 A2ASecBench 真实结果构建授权图并生成统计报告与三类图视图。
- hybrid enforcement、攻击模式复用仍按路线逐步实现。

## 目录

```text
LTAM_agent/
  docs/        设计文档、实现路线、实验设计
  src/ltam/
    innovation_1_personal_authorization_graph/
      actiontoken/
    innovation_2_hybrid_enforcement/
    innovation_3_federated_attack_patterns/
    shared/runtime/
    broker/
    visualization/
    adapters/
  scripts/    可执行脚本入口
  tests/      单元测试和集成测试
  data/       traces、graphs、patterns、reports
  configs/    策略、路径和实验配置
```

## 实现顺序

1. ActionToken lineage 与 ExecutionReceipt，作为授权图可信输入。已完成最小实现。
2. SGX 保护的带权个性化授权图。
3. Tool Broker、canonical action 和静态硬规则。
4. Hybrid enforcement：授权图查询、漂移检测、权限洗白检测、链路级降权。
5. 越权子图抽象、攻击模式库、签名更新和本地匹配。
6. 外部真实多 Agent 工程接入与实验报告。
