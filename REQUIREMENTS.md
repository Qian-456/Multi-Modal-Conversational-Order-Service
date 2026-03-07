# Multi-Modal Reliable Order Agent
## 构建生产级 AI 系统，而不仅仅是 Demo

**项目状态:** 开发中 (Tier 2+ 工程标准)
**目标:** 80-120 小时工程投入
**技术栈:** Python, LangGraph, DeepSeek/Qwen, SQLite, Loguru, Tenacity

---

## 🚀 愿景 (The Vision)
大多数 AI 教程止步于“能跑通”。我们致力于构建**“持续稳定运行”**的系统。

本项目展示了如何跨越 **LLM 能力**与**系统可靠性**之间的鸿沟。我们正在设计一个多模态订单服务 Agent，它不仅能处理模糊的用户请求、执行复杂的任务拆解，还能通过强大的弹性设计抵御外部 API 的故障。

旨在成为 **Reliable Agent Engineering（可靠 Agent 工程）** 的参考实现。

## 🧩 核心能力 (The "Brain")
1.  **模糊订单检索 (Fuzzy Order Retrieval)**: 利用基于 LLM 的时间解析和语义过滤，将“我上周买送给女朋友的那个红色礼盒”解析为具体的数据库记录。
2.  **任务拆解 (Task Decomposition)**: 将复杂请求（例如，“查一下发票，顺便帮我改个地址”）拆解为具有依赖关系的子任务。
3.  **语音交互 (Voice Interaction)**: (计划中) 支持无缝的语音对话进行订单管理，实现真正的对话式 Agent。
4.  **上下文感知 (Context Awareness)**: 记忆用户约束（例如，“我周二不在家”），并提供主动建议。

## 🛡️ 工程可靠性 (The "Body")
这是本项目与众不同的地方。我们将 LLM 视为不可靠的外部依赖。

*   **熔断器 (Circuit Breakers)**: 当 LLM 提供商宕机时，保护系统免受级联故障的影响。
*   **智能降级 (Smart Fallbacks)**: 主模型 (DeepSeek) → 备用模型 (Qwen) → 规则降级。
*   **异步与流式 (Async & Streaming)**: 全 `asyncio` 实现，支持 token 级流式输出，实现极低的 TTFT (首字响应时间)。
*   **可观测性 (Observability)**: 对工具调用、状态流转和延迟指标进行结构化日志记录。

## 🛠️ 技术栈 (Technology Stack)
*   **编排**: LangGraph (有状态、循环图架构)
*   **LLMs**: DeepSeek V3 (主), Qwen flash (备)
*   **数据库**: SQLite
*   **弹性**: 自定义熔断器与重试逻辑
*   **日志**: Loguru

## 🗺️ 路线图与现状 (Roadmap & Current Status)
- [x] **第一阶段: 核心架构** (已完成)
    - LangGraph 设置，状态管理，异步循环。
- [x] **第二阶段: 可靠性层** (已完成)
    - 熔断器实现，降级策略，重试/超时装饰器。
- [ ] **第三阶段: 代码重构与架构清理** (当前优先级)
    - 清理 AI 生成的技术债务。
    - 将代码库重构为清晰、模块化的架构。
    - 移除冗余代码并优化导入。
- [ ] **第四阶段: 高级 Agent 能力** (未来)
    - 模糊检索逻辑，复杂任务规划。
- [ ] **第五阶段: 语音接口集成** (未来)
    - 语音转文字 (STT) 与 文字转语音 (TTS) 集成。

## 🤝 合作机会 (Collaboration Opportunities)
我们正在寻找 1-2 位工程合作伙伴加入这段旅程。如果你符合以下条件，这里将非常适合你：

*   你想超越基础的 RAG/Chatbot 教程。
*   你对 **AI 基础设施** 和 **系统设计** 感兴趣。
*   你想打造一个展示 **Senior/Staff 级别** 工程实践的作品集项目。

**感兴趣？** 请查看代码或留言！
