from typing import List, Set
import asyncio
from nodes.strategies import (
    DeepSeekClient, 
    QwenClient, 
    DeepSeekStrategy, 
    QwenFlashStrategy, 
    RuleBasedStrategy,
    LLMStrategy,
    LLMClient
)
from common_core.logger import logger

class ServiceManager:
    """
    Singleton manager for tracking and shutting down services (like LLM clients).
    """
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ServiceManager, cls).__new__(cls)
            cls._instance._clients: Set[LLMClient] = set()
        return cls._instance

    def register_client(self, client: LLMClient):
        """Register an LLM client to be managed."""
        self._clients.add(client)
        logger.debug(f"Registered client: {client.__class__.__name__}")

    async def shutdown_services(self):
        """Shutdown all registered services."""
        logger.info(f"Shutting down {len(self._clients)} services...")
        shutdown_tasks = []
        for client in self._clients:
            shutdown_tasks.append(client.aclose())
        
        if shutdown_tasks:
            await asyncio.gather(*shutdown_tasks, return_exceptions=True)
        
        self._clients.clear()
        logger.info("All services shut down.")

def get_service_manager() -> ServiceManager:
    """Get the singleton instance of ServiceManager."""
    return ServiceManager()

def create_strategies() -> List[LLMStrategy]:
    """
    Initialize LLM clients, register them with ServiceManager, and wrap them in strategies.
    
    Returns:
        List[LLMStrategy]: A list of configured strategies (Primary -> Backup -> Fallback).
    """
    manager = get_service_manager()

    # Initialize clients
    # Note: These clients expect environment variables to be set
    deepseek_client = DeepSeekClient()
    qwen_client = QwenClient()
    
    # Register clients for graceful shutdown
    manager.register_client(deepseek_client)
    manager.register_client(qwen_client)
    
    # Initialize strategies with injected clients
    strategies = [
        DeepSeekStrategy(client=deepseek_client),   # Primary: DeepSeek
        QwenFlashStrategy(client=qwen_client),      # Backup: Qwen-3.5-Flash
        RuleBasedStrategy()                         # Fallback: Static response
    ]
    
    return strategies
