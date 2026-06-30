# ActionToken Credential Layer

本目录是创新点 1 的可信凭证层，负责把多 Agent 任务执行中的委托和外部副作用动作转换为可验证凭证。

当前状态：已完成最小可运行实现，并通过 `tests/test_token_lineage.py`。

## 职责

- 定义 RootCapability、LLMPlanToken、DelegationToken、ActionToken、ExecutionReceipt。
- 签发、验证、重建 token lineage。
- 绑定 agent、task、parent token、scope、canonical action、params hash、nonce、lineage hash。
- 为 Personal Authorization Graph 提供可信输入。

## 不做

- 不维护授权图。
- 不做最终防御裁决。
- 不实现攻击模式聚合。
- 不依赖具体 benchmark。

## 已实现能力

- `Scope` 的子权限约束和单动作授权判断。
- RootCapability、LLMPlanToken、DelegationToken、ActionToken 的签发和 HMAC 验证。
- parent token、agent id、scope、canonical action hash、params hash、nonce、lineage hash 绑定。
- `RootCapability -> LLMPlanToken -> DelegationToken -> ActionToken` lineage 重建。
- ExecutionReceipt 与 ActionToken、decision、result hash 的绑定和篡改检测。
