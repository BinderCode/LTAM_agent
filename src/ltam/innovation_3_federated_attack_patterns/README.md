# Innovation 3: Federated Attack Pattern Reuse

本目录实现 **越权子图抽象与联邦攻击模式复用**。

## 核心思想

端侧 LTAM 从本地 Personal Authorization Graph 中被标记的越权链路抽象 escalation subgraph，并生成隐私保护风险摘要。云端对多客户端摘要去重、聚类、评级和签名分发，端侧用签名模式提前阻断相似攻击变体。

## 职责

- 从越权子图抽象隐私保护风险摘要。
- 去重、聚类、计数、评级攻击模式。
- 生成和验证签名攻击资产更新包。
- 在端侧匹配相似攻击模式，辅助提前阻断。

## 不做

- 不上传原始 prompt、文件路径、文件内容或完整工具参数。
- 不替代本地个性化授权图。
- 不替代创新点 2 的最终 enforcement 裁决。
