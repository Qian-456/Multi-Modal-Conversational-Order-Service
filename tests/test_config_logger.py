import os
import pytest
from common_core.config import AppConfig
from common_core.logger import LoggerManager, logger

def test_config_loading():
    # Set environment variables for testing
    os.environ["DASHSCOPE_API_KEY"] = "test_dashscope_key"
    os.environ["DEEPSEEK_API_KEY"] = "test_deepseek_key"
    os.environ["DB_PATH"] = "test.db"
    
    config = AppConfig()
    
    assert config.DASHSCOPE_API_KEY == "test_dashscope_key"
    assert config.DEEPSEEK_API_KEY == "test_deepseek_key"
    assert config.DB_PATH == "test.db"
    assert config.PROJECT_NAME == "Multi-Modal Conversational Order Service"
    assert config.logging.LOG_LEVEL == "INFO"

def test_logger_setup(tmp_path):
    log_dir = tmp_path / "logs"
    LoggerManager.setup(log_dir=str(log_dir), level="DEBUG")
    
    logger.info("Test info message")
    logger.error("Test error message")
    
    assert (log_dir / "app.log").exists()
    assert (log_dir / "error.log").exists()
    
    with open(log_dir / "app.log", "r", encoding="utf-8") as f:
        content = f.read()
        assert "Test info message" in content
        assert "Test error message" in content

    with open(log_dir / "error.log", "r", encoding="utf-8") as f:
        content = f.read()
        assert "Test error message" in content
        assert "Test info message" not in content
