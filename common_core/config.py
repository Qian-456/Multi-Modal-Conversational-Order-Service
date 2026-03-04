from typing import Optional, Literal
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class BaseLoggingSettings(BaseSettings):
    """通用日志配置基类"""
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    LOG_DIR: str = "logs"
    LOG_RETENTION: str = "30 days"
    LOG_ROTATION: str = "10 MB"

class BaseLLMSettings(BaseSettings):
    """通用 LLM 配置基类"""
    API_KEY: Optional[str] = Field(None, description="LLM API Key")
    BASE_URL: Optional[str] = Field(None, description="LLM Base URL")
    MODEL: str = "deepseek-chat"
    TEMPERATURE: float = 0.7
    TIMEOUT: int = 60

    @field_validator("BASE_URL")
    @classmethod
    def validate_url(cls, v: Optional[str]) -> Optional[str]:
        if v:
            v = v.rstrip("/")
            if not v.startswith(("http://", "https://")):
                raise ValueError("URL must start with http:// or https://")
        return v

class BaseAppConfig(BaseSettings):
    """
    应用配置基类
    """
    PROJECT_NAME: str = "My Project"
    DEBUG: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding='utf-8',
        extra="ignore",
        env_nested_delimiter="__"  # Allow nested settings via env vars like logging__LOG_LEVEL
    )

class AppConfig(BaseAppConfig):
    """
    具体应用配置
    """
    PROJECT_NAME: str = "Multi-Modal Conversational Order Service"
    
    # Nested settings
    logging: BaseLoggingSettings = BaseLoggingSettings()
    
    # API Keys
    DEEPSEEK_API_KEY: Optional[str] = Field(None, description="DeepSeek API Key")
    DASHSCOPE_API_KEY: Optional[str] = Field(None, description="DashScope API Key")
    
    # Database
    DB_PATH: str = Field("order_service.db", description="Path to SQLite database")

# Global instance
settings = AppConfig()
