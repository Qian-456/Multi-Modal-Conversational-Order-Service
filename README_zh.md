# 多模态对话式订单服务 (LangGraph 工作流)

本项目是一个基于 LangGraph、DashScope (通义千问) 和 DeepSeek 的对话式订单查询机器人。它采用了健壮的弹性架构，具备状态管理、工具调用、会话持久化以及高级错误处理策略。

## 核心特性

- **LangGraph 工作流**：采用基于图的架构，使用 `AgentState` 管理对话流程。
- **多 LLM 策略**：实现了降级策略模式：
  1.  **首选**：DeepSeek (`deepseek-chat`)
  2.  **备用**：Qwen (`qwen-flash`) via DashScope
  3.  **兜底**：静态规则回复
- **弹性机制 (Resilience)**：
  - **熔断器 (Circuit Breaker)**：通过暂时禁用故障服务来防止级联故障。
  - **指数退避重试**：自动重试失败的 API 调用。
  - **超时控制**：对 LLM 调用强制执行严格的时间限制，防止挂起。
- **异步与流式**：全异步架构，支持实时 Token 流式输出，提供更好的用户体验。
- **工具调用**：包含 `query_order` 工具，用于从本地 SQLite 数据库查询订单详情。
- **会话持久化**：使用 `AsyncSqliteSaver` 管理会话状态。

## 架构设计

工作流包含以下节点：
1.  **chat_bot**：处理用户输入的异步 LLM 节点。它使用 `ResilienceManager` 安全地调用 LLM，并决定是否调用工具或直接回复。
2.  **tools** (`ToolNode`)：执行请求的工具（例如 `query_order`）并将结果返回给 `chat_bot`。

### 弹性层
- **ResilienceManager**：单例管理器，负责管理 `CircuitBreaker` 实例的生命周期，确保状态在不同请求周期之间持久化。
- **装饰器**：`with_aretry` 和 `with_atimeout` 提供细粒度的函数执行控制。

## 安装与配置

1.  **安装依赖**：
    ```bash
    pip install -r requirements.txt
    ```

2.  **配置**：
    - 复制 `.env.example` 到 `.env`。
    - 在 `.env` 中设置您的 API Key：
      ```
      DASHSCOPE_API_KEY=your_qwen_key
      DEEPSEEK_API_KEY=your_deepseek_key
      ```

3.  **运行测试**：
    ```bash
    pytest
    ```

4.  **启动机器人**：
    ```bash
    python main.py
    ```

## 数据库

项目使用本地 SQLite 数据库 (`orders.db`)。`common_core/database.py` 模块处理初始化和连接。`populate_test_data` 辅助函数会在启动时注入测试数据。
