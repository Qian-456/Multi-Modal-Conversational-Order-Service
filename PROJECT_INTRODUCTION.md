# Multi-Modal Reliable Order Agent
## Building a Production-Grade AI System, Not Just a Demo

**Project Status:** Active Development (Tier 2+ Engineering Standard)
**Target:** 80-120 Hours Engineering Effort
**Tech Stack:** Python, LangGraph, DeepSeek/Qwen, SQLite, Loguru, Tenacity

---

## 🚀 The Vision
Most AI tutorials stop at "It works!" We are building for **"It stays working."**

This project demonstrates how to bridge the gap between **LLM Capabilities** and **System Reliability**. We are engineering a Multi-Modal Order Service Agent that can handle fuzzy user requests, execute complex task decompositions, and survive external API failures through robust resilience patterns.

It is designed to be a reference implementation for **Reliable Agent Engineering**.

## 🧩 Core Capabilities (The "Brain")
1.  **Fuzzy Order Retrieval**: resolving "that red gift I bought last week" to specific database records using LLM-based time parsing and semantic filtering.
2.  **Task Decomposition**: Breaking down complex requests (e.g., "Check my invoice and change address") into dependency-aware sub-tasks.
3.  **Multi-Modal Lookup**: (Planned) OCR-based order tracking from uploaded shipping labels.
4.  **Context Awareness**: Remembering user constraints (e.g., "I'm not home on Tuesdays") to provide proactive suggestions.

## 🛡️ Engineering Reliability (The "Body")
This is what sets this project apart. We treat LLMs as unreliable external dependencies.

*   **Circuit Breakers**: Protecting the system from cascading failures when LLM providers go down.
*   **Smart Fallbacks**: Primary (DeepSeek) → Backup (Qwen) → Rule-based degradation.
*   **Async & Streaming**: Full `asyncio` implementation with token-by-token streaming for low TTFT (Time To First Token).
*   **Observability**: Structured logging of tool calls, state transitions, and latency metrics.

## 🛠️ Technology Stack
*   **Orchestration**: LangGraph (Stateful, cyclic graph architecture)
*   **LLMs**: DeepSeek V3 (Primary), Qwen flash (Backup)
*   **Database**: SQLite 
*   **Resilience**: Custom Circuit Breaker & Retry logic 
*   **Logging**: Loguru

## 🗺️ Roadmap & Current Status
- [x] **Phase 1: Architecture Core** (Completed)
    - LangGraph setup, State management, Async loop.
- [x] **Phase 2: Reliability Layer** (Completed)
    - Circuit Breaker implementation, Fallback strategies, Retry/Timeout decorators.
- [ ] **Phase 3: Code Refactoring & Architecture Cleanup** (Immediate Priority)
    - Clean up AI-generated technical debt.
    - Refactor codebase into a clean, modular architecture.
    - Remove redundant code and optimize imports.
- [ ] **Phase 4: Advanced Agentic Capabilities** (Future)
    - Fuzzy retrieval logic, Complex task planning.
- [ ] **Phase 5: Multi-Modal Integration** (Future)
    - OCR integration.

## 🤝 Collaboration Opportunities
We are looking for 1-2 engineering partners to join this journey. This is perfect for you if:

*   You want to move beyond basic RAG/Chatbot tutorials.
*   You are interested in **AI Infrastructure** and **System Design**.
*   You want to build a portfolio piece that demonstrates **Senior/Staff level** engineering practices.

**Interested?** Check out the code or drop a message!
