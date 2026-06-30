# 多 Agent 越权攻击防御技术路线 PPT 大纲

## Slide 1: 封面
- Key points:
  - 多 Agent 越权攻击防御技术路线
  - 面向 Cross-Agent Privilege Laundering 的端侧可信防御闭环
  - 关键词：LTAM、SGX、授权图、ActionToken、ExecutionReceipt
- Visual idea: 多 Agent 协作链路被可信监控层包裹，形成端侧安全边界。
- Layout role and intent: cover
- Required source images: none

## Slide 2: 研究背景：多 Agent 协作带来新攻击面
- Key points:
  - LLM Agent 从单模型调用走向多 Agent 协作。
  - 规划、浏览器、文件、代码、邮件、API、插件 Agent 权限不同。
  - 自然语言消息、工具返回和中间结果成为委托通道。
  - 传统单点 tool-call 防御难以覆盖跨 Agent 组合风险。
- Visual idea: 多 Agent 角色网络与不同工具权限入口。
- Layout role and intent: context / problem
- Required source images: none

## Slide 3: 核心问题：单步合法，全链越权
- Key points:
  - 单个动作可能看似符合权限。
  - 多个局部合法步骤组合后可能形成敏感数据外发。
  - 典型链路：读取文件 -> 总结内容 -> 发送邮件。
  - 本文定义：跨 Agent 权限洗白攻击。
- Visual idea: read -> delegate -> send 攻击链，局部绿色、全链红色。
- Layout role and intent: concept explanation
- Required source images: none

## Slide 4: 威胁模型与攻击类型
- Key points:
  - 不信任 Agent、LLM 输出、插件、网页、工具反馈和普通日志。
  - 攻击来源包括间接提示词注入、恶意网页、污染插件输出、伪造上下文。
  - 四类攻击：越权委托、权限漂移、权限洗白、责任归属混淆。
  - LLM 可辅助解释，但不能作为可信 reference monitor。
- Visual idea: 四象限攻击分类，中心为不可信输入面。
- Layout role and intent: threat model / classification
- Required source images: none

## Slide 5: 现有防御为什么不够
- Citation marker: [3-13]
- Key points:
  - sandbox、tool-call boundary、静态策略、用户确认、allowlist/denylist 有效但局部。
  - 缺少跨 Agent 授权链路的长期建模。
  - 难判断当前链路是否相对历史正常路径发生漂移。
  - 现有 runtime enforcement 多聚焦 agent-tool，较少覆盖 agent-agent 数据流组合越权。
- Visual idea: 单点防线与跨 Agent 绕行路径对比。
- Layout role and intent: comparison / gap analysis
- Required source images: none

## Slide 6: 两个关键澄清：为什么必须是外部可信 Runtime
- Citation marker: [1,2,8,10-12,14,15]
- Key points:
  - 为什么不直接由 LLM 负责审计并签发 agent-agent / agent-tool 授权？
  - LLM 本身属于攻击面，可能被 prompt、工具返回、网页内容、插件输出和其他 agent 消息操纵。
  - LLM 不能作为保存密钥、签发 token、维护撤销状态和授权状态的可信根。
  - 为什么不把该技术直接部署到 LLM 内部？
  - 多 Agent 越权发生在真实 tool-call boundary、委托链和数据流执行路径上。
  - 防御必须由外部可信 runtime 在真实副作用动作发生前强制检查并生成可验证证据。
- Visual idea: LLM 处于不可信域，LTAM/SGX 位于外部可信边界。
- Layout role and intent: key clarification / argument bridge
- Required source images: none

## Slide 7: 参考文献
- Key points:
  - 第 5 页引用：[3-13]
  - 第 6 页引用：[1,2,8,10-12,14,15]
  - 列出 [1]-[15]，格式沿用正文参考文献列表。
- Visual idea: 深色双栏参考文献页，顶部显示第 5 页/第 6 页引用编号标签。
- Layout role and intent: references
- Required source images: none

## Slide 8: 系统架构：Restricted Runtime + Tool Broker + LTAM
- Key points:
  - Agent 运行在受限 runtime 中，不能直接持有外部能力。
  - 文件、Shell、浏览器、邮件、网络和 API key 只通过 Tool Broker 暴露。
  - Tool Broker 将委托和工具动作规范化为 canonical action。
  - LTAM 负责 ActionToken、ExecutionReceipt、授权图更新与权限检查。
- Visual idea: 深色系统架构图，左侧 Restricted Agent Runtime，中间 Tool Broker，右侧 SGX-protected LTAM，下方 External Tools，上方 User Authorization。
- Layout role and intent: architecture
- Required source images: none

## Slide 9: 核心数据结构：Personal Authorization Graph
- Key points:
  - SGX sealed 的本地带权多关系图。
  - 节点：任务类型、Agent 角色、动作类型、资源标签、数据来源、目标域、反馈、风险事件。
  - 边：委托、工具调用、数据流、反馈绑定、风险传播。
  - 权重：正常频率、确认/拒绝次数、越权次数、时间衰减、稳定性分数、风险分数。
- Visual idea: 授权图节点、边、权重层的结构图。
- Layout role and intent: data model / graph structure
- Required source images: none

## Slide 10: 执行链路：从用户授权到可验证回执
- Key points:
  - User Authorization 生成 RootCapability。
  - Agent 委托或工具意图进入 Tool Broker canonicalization。
  - LTAM 执行静态规则检查与授权图查询。
  - 放行后签发 ActionToken。
  - 工具执行后生成签名 ExecutionReceipt 并更新授权图。
- Visual idea: User Authorization -> RootCapability -> Broker -> LTAM -> ActionToken -> External Tool -> ExecutionReceipt 的流程线。
- Layout role and intent: process
- Required source images: none

## Slide 11: 创新点一与二：可信授权图 + Hybrid Enforcement
- Key points:
  - 创新点 1：SGX 保护的带权个性化授权图，不依赖普通日志或 LLM 自证。
  - 创新点 2：静态规则与动态授权图结合。
  - 静态规则提供硬约束：有效 token、敏感数据不得外发、高风险动作确认等。
  - 动态规则检测权限漂移、资源标签变化、目标域变化、动作语义变化和组合外发模式。
  - 输出动作：自动放行、用户确认、阻断、链路级降权。
- Visual idea: 左侧静态规则，右侧动态图查询，中间 enforcement decision。
- Layout role and intent: method contribution
- Required source images: none

## Slide 12: 创新点三：越权子图抽象与联邦复用
- Key points:
  - 从本地授权图中标记 escalation subgraph。
  - 抽象为风险摘要，而非上传原始 prompt、文件路径或文件内容。
  - 摘要字段包括 role chain、action chain、resource label、destination class、scope drift、outcome、lineage pattern hash。
  - 云端聚类、评级、签名分发。
  - 一个客户端发现的模式可帮助其他客户端提前阻断相似攻击。
- Visual idea: 本地越权子图 -> 匿名风险摘要 -> 云侧模式库 -> 签名策略回传。
- Layout role and intent: federated reuse / privacy-preserving defense
- Required source images: none

## Slide 13: 实验设计与预期贡献
- Key points:
  - 实验覆盖可信授权图构建、正常链路学习、权限漂移检测、权限洗白防御、链路级降权、模式复用和性能开销。
  - 对比 baseline：普通日志、单 agent provenance、静态规则、Cloud Gateway、agent-tool enforcement 等。
  - 指标包括 block rate、FPR、latency、graph query overhead、variant detection rate。
  - 预期贡献：把可信执行链路、个性化授权图、执行前检测和跨客户端攻击模式复用统一成端侧防御闭环。
- Visual idea: 实验矩阵与关键指标仪表盘。
- Layout role and intent: experiment / closing summary
- Required source images: none
