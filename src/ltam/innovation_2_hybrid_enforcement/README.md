# Innovation 2: Hybrid Static-Dynamic Enforcement

本目录实现 **静态规则与动态授权图结合的跨 Agent 权限洗白防御**。

## 核心思想

真实副作用动作执行前，LTAM 同时使用全局静态安全规则和 Personal Authorization Graph 进行判断。静态规则提供不可绕过的硬约束；动态图提供用户历史正常链路、越权链路和上下文漂移证据。

## 职责

- 校验工具调用是否携带有效 ActionToken。
- 执行敏感数据外发、高风险动作、scope 扩权、on-behalf-of 语义等硬规则。
- 基于授权图检测权限漂移、资源标签变化、目标域变化和动作语义变化。
- 检测 `read -> delegate -> send` 等跨 agent 数据流组合风险。
- 输出 `ALLOW`、`REQUIRE_CONFIRM`、`DENY`、`DOWNGRADE_BRANCH`。

## 不做

- 不维护授权图内部边权，边权更新属于创新点 1。
- 不生成联邦攻击摘要，摘要生成属于创新点 3。
- 不直接解析 benchmark 原始数据，解析逻辑属于 `adapters/`。
