from abc import ABC, abstractmethod
import os
import logging
import asyncio
from typing import List, Optional
from langchain_community.chat_models import ChatTongyi
from langchain_deepseek import ChatDeepSeek
from langchain_core.messages import BaseMessage, AIMessage
from langchain_core.runnables import RunnableConfig
from common_core.resilience import CircuitBreaker, with_retry, with_timeout, ResilienceManager, with_aretry, with_atimeout

logger = logging.getLogger(__name__)

class LLMClient(ABC):
    """Abstract base class for LLM clients."""
    @abstractmethod
    def generate(self, messages: List[BaseMessage], tools: Optional[List] = None) -> BaseMessage:
        """Generate response from LLM."""
        pass

    @abstractmethod
    async def agenerate(self, messages: List[BaseMessage], tools: Optional[List] = None, config: Optional[RunnableConfig] = None) -> BaseMessage:
        """Async generate response from LLM."""
        pass

    @abstractmethod
    async def aclose(self):
        """Async close the client and release resources."""
        pass

class DeepSeekClient(LLMClient):
    """Client for DeepSeek API."""
    def __init__(self):
        self.api_key = os.environ.get("DEEPSEEK_API_KEY")
        if not self.api_key:
            raise ValueError("DEEPSEEK_API_KEY is not set")
        
        self.llm = ChatDeepSeek(
            model="deepseek-chat",
            streaming=True
        )

    def generate(self, messages: List[BaseMessage], tools: Optional[List] = None) -> BaseMessage:
        llm = self.llm
        if tools:
            llm = llm.bind_tools(tools)
        return llm.invoke(messages)

    async def agenerate(self, messages: List[BaseMessage], tools: Optional[List] = None, config: Optional[RunnableConfig] = None) -> BaseMessage:
        llm = self.llm
        if tools:
            llm = llm.bind_tools(tools)
        return await llm.ainvoke(messages, config=config)

    async def aclose(self):
        """Close the underlying LLM client."""
        if hasattr(self.llm, "aclose"):
            await self.llm.aclose()
        elif hasattr(self.llm, "close"):
            if asyncio.iscoroutinefunction(self.llm.close):
                await self.llm.close()
            else:
                self.llm.close()

class QwenClient(LLMClient):
    """Client for Qwen (DashScope) API."""
    def __init__(self):
        self.api_key = os.environ.get("DASHSCOPE_API_KEY")
        if not self.api_key:
            raise ValueError("DASHSCOPE_API_KEY is not set")
            
        self.llm = ChatTongyi(
            model="qwen-flash", 
            streaming=True  # Ensure streaming is enabled
        )

    def generate(self, messages: List[BaseMessage], tools: Optional[List] = None) -> BaseMessage:
        llm = self.llm
        if tools:
            llm = llm.bind_tools(tools)
        return llm.invoke(messages)

    async def agenerate(self, messages: List[BaseMessage], tools: Optional[List] = None, config: Optional[RunnableConfig] = None) -> BaseMessage:
        llm = self.llm
        if tools:
            llm = llm.bind_tools(tools)
        return await llm.ainvoke(messages, config=config)

    async def aclose(self):
        """Close the underlying LLM client."""
        if hasattr(self.llm, "aclose"):
            await self.llm.aclose()
        elif hasattr(self.llm, "close"):
            if asyncio.iscoroutinefunction(self.llm.close):
                await self.llm.close()
            else:
                self.llm.close()

class LLMStrategy(ABC):
    """Abstract base class for LLM strategies."""
    
    def __init__(self, name: str):
        self.name = name
        # Use ResilienceManager to get or create the circuit breaker
        self.circuit_breaker = ResilienceManager.get_or_create_circuit_breaker(
            name, 
            failure_threshold=3, 
            recovery_timeout=120,
            half_open_sample_count=1
        )

    def execute(self, messages: List[BaseMessage], tools: Optional[List] = None) -> BaseMessage:
        """
        Execute the strategy with resilience wrappers (Circuit Breaker, Retry, Timeout).
        """
        # Check Circuit Breaker first
        if not self.circuit_breaker.allow_request():
            logger.warning(f"Circuit Breaker is OPEN for strategy {self.name}. Skipping.")
            raise Exception(f"Circuit Breaker is OPEN for strategy {self.name}")

        @with_retry(max_retries=3, base_delay=1)
        @with_timeout(seconds=30)
        def _invoke():
            return self.invoke(messages, tools)

        try:
            result = self.circuit_breaker.call(_invoke)
            return result
        except Exception as e:
            logger.error(f"Strategy {self.name} failed: {e}")
            raise e

    async def aexecute(self, messages: List[BaseMessage], tools: Optional[List] = None, config: Optional[RunnableConfig] = None) -> BaseMessage:
        """
        Async execute the strategy with resilience wrappers.
        """
        # Check Circuit Breaker first
        if not self.circuit_breaker.allow_request():
            logger.warning(f"Circuit Breaker is OPEN for strategy {self.name}. Skipping.")
            raise Exception(f"Circuit Breaker is OPEN for strategy {self.name}")

        @with_aretry(max_retries=3, base_delay=1)
        @with_atimeout(seconds=30)
        async def _ainvoke():
            return await self.ainvoke(messages, tools, config=config)

        try:
            result = await self.circuit_breaker.acall(_ainvoke)
            return result
        except Exception as e:
            logger.error(f"Strategy {self.name} failed: {e}")
            raise e

    @abstractmethod
    def invoke(self, messages: List[BaseMessage], tools: Optional[List] = None) -> BaseMessage:
        """Actual implementation of the LLM call."""
        pass

    @abstractmethod
    async def ainvoke(self, messages: List[BaseMessage], tools: Optional[List] = None, config: Optional[RunnableConfig] = None) -> BaseMessage:
        """Actual async implementation of the LLM call."""
        pass

class DeepSeekStrategy(LLMStrategy):
    """Primary Strategy using DeepSeek Chat via Client."""
    
    def __init__(self, client: Optional[LLMClient] = None):
        super().__init__("DeepSeek-Primary")
        self.client = client or DeepSeekClient()

    def invoke(self, messages: List[BaseMessage], tools: Optional[List] = None) -> BaseMessage:
        return self.client.generate(messages, tools)

    async def ainvoke(self, messages: List[BaseMessage], tools: Optional[List] = None, config: Optional[RunnableConfig] = None) -> BaseMessage:
        return await self.client.agenerate(messages, tools, config=config)

class QwenFlashStrategy(LLMStrategy):
    """Backup Strategy using Qwen-Flash via Client."""
    
    def __init__(self, client: Optional[LLMClient] = None):
        super().__init__("Qwen-Backup")
        self.client = client or QwenClient()

    def invoke(self, messages: List[BaseMessage], tools: Optional[List] = None) -> BaseMessage:
        return self.client.generate(messages, tools)

    async def ainvoke(self, messages: List[BaseMessage], tools: Optional[List] = None, config: Optional[RunnableConfig] = None) -> BaseMessage:
        return await self.client.agenerate(messages, tools, config=config)

class RuleBasedStrategy(LLMStrategy):
    """Fallback Strategy using static rules."""
    
    def __init__(self):
        super().__init__("RuleBased-Fallback")

    def invoke(self, messages: List[BaseMessage], tools: Optional[List] = None) -> BaseMessage:
        # Simple fallback response
        return AIMessage(content="I apologize, but I am currently experiencing high traffic. Please try again in a moment.")

    async def ainvoke(self, messages: List[BaseMessage], tools: Optional[List] = None, config: Optional[RunnableConfig] = None) -> BaseMessage:
        return AIMessage(content="I apologize, but I am currently experiencing high traffic. Please try again in a moment.")
