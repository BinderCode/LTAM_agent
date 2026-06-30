# Innovation 1: SGX-Protected Weighted Personal Authorization Graph

本目录实现 **SGX 保护的带权个性化授权图**。

## 核心思想

LTAM 将真实 agent-agent 委托、agent-tool 动作、ActionToken lineage、ExecutionReceipt、用户确认/拒绝/撤销反馈和越权事件沉淀为本地可信带权多关系图。该图不是普通日志，也不是 LLM 自证，而是端侧可信执行边界中的授权记忆。

## 子模块

- `actiontoken/`：ActionToken、DelegationToken、LLMPlanToken、ExecutionReceipt 的可信凭证层。
- `graph_schema.py`：授权图节点、边、权重、查询结果和降级结果。
- `authorization_graph.py`：带权多关系图主体。
- `graph_store.py`：图快照和 append-only 更新事件。
- `graph_update.py`：用户反馈、正常执行和越权事件驱动的边权更新。
- `graph_query.py`：稳定路径、风险路径和相似路径查询。
- `downgrade.py`：越权后的链路级降权。

## 不做

- 不做最终阻断裁决，裁决属于创新点 2。
- 不上传攻击摘要，摘要和复用属于创新点 3。
- 不写 benchmark 特定解析逻辑，解析逻辑属于 `adapters/`。
