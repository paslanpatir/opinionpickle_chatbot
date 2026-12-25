"""
Configuration module for the blog chatbot
"""
import os
from typing import Optional, List
from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator, model_validator

# Load environment variables
load_dotenv()


class ConfigModel(BaseModel):
    """Application configuration with Pydantic validation"""
    
    blog_url: str = Field(default="https://www.opinionpickle.com", description="Blog URL to scrape")
    llm_model: str = Field(default="gpt-4", description="LLM model name")
    llm_provider: str = Field(default="openai", description="LLM provider (openai or anthropic)")
    openai_api_key: Optional[str] = Field(None, description="OpenAI API key")
    anthropic_api_key: Optional[str] = Field(None, description="Anthropic API key")
    embedding_model: str = Field(default="all-MiniLM-L6-v2", description="Embedding model name")
    chroma_persist_dir: str = Field(default="./chroma_db", description="ChromaDB persistence directory")
    dynamodb_table_name: str = Field(default="blog-posts", description="DynamoDB table name")
    dynamodb_region: str = Field(default="us-east-1", description="AWS region for DynamoDB")
    dynamodb_endpoint_url: Optional[str] = Field(None, description="DynamoDB endpoint URL (for local testing)")
    mcp_server_path: Optional[str] = Field(None, description="MCP server executable path")
    mcp_server_args: List[str] = Field(default_factory=list, description="MCP server arguments")
    max_pages: Optional[int] = Field(None, description="Maximum pages to scrape (None = no limit)")
    prompts_dir: str = Field(default="prompts/templates", description="Directory containing prompt templates")
    
    @field_validator('llm_provider')
    @classmethod
    def validate_provider(cls, v: str) -> str:
        """Validate LLM provider"""
        if v not in ['openai', 'anthropic']:
            raise ValueError('LLM provider must be "openai" or "anthropic"')
        return v
    
    @field_validator('blog_url')
    @classmethod
    def validate_url(cls, v: str) -> str:
        """Validate blog URL"""
        if not v.startswith(('http://', 'https://')):
            raise ValueError('Blog URL must start with http:// or https://')
        return v
    
    @model_validator(mode='after')
    def validate_api_keys(self):
        """Validate API keys based on provider"""
        if self.llm_provider == "openai" and not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when using OpenAI")
        if self.llm_provider == "anthropic" and not self.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is required when using Anthropic")
        return self
    
    @classmethod
    def from_env(cls) -> 'ConfigModel':
        """Create Config from environment variables"""
        return cls(
            blog_url=os.getenv("BLOG_URL", "https://www.opinionpickle.com"),
            llm_model=os.getenv("LLM_MODEL", "gpt-4"),
            llm_provider=os.getenv("LLM_PROVIDER", "openai"),
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
            embedding_model=os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2"),
            chroma_persist_dir=os.getenv("CHROMA_PERSIST_DIR", "./chroma_db"),
            dynamodb_table_name=os.getenv("DYNAMODB_TABLE_NAME", "blog-posts"),
            dynamodb_region=os.getenv("DYNAMODB_REGION", "us-east-1"),
            dynamodb_endpoint_url=os.getenv("DYNAMODB_ENDPOINT_URL"),
            mcp_server_path=os.getenv("MCP_SERVER_PATH"),
            mcp_server_args=os.getenv("MCP_SERVER_ARGS", "").split() if os.getenv("MCP_SERVER_ARGS") else [],
            max_pages=int(os.getenv("MAX_PAGES", "0")) or None,
            prompts_dir=os.getenv("PROMPTS_DIR", "prompts/templates")
        )


# Global config instance
_config_instance: Optional[ConfigModel] = None


def _get_config() -> ConfigModel:
    """Get global config instance"""
    global _config_instance
    if _config_instance is None:
        _config_instance = ConfigModel.from_env()
    return _config_instance


# Backward compatibility class
class Config:
    """Application configuration (backward compatible interface)"""
    
    @staticmethod
    def _get_attr(name: str):
        """Get attribute from config model"""
        config = _get_config()
        # Map uppercase names to model attributes
        name_mapping = {
            'BLOG_URL': 'blog_url',
            'LLM_MODEL': 'llm_model',
            'LLM_PROVIDER': 'llm_provider',
            'OPENAI_API_KEY': 'openai_api_key',
            'ANTHROPIC_API_KEY': 'anthropic_api_key',
            'EMBEDDING_MODEL': 'embedding_model',
            'CHROMA_PERSIST_DIR': 'chroma_persist_dir',
            'DYNAMODB_TABLE_NAME': 'dynamodb_table_name',
            'DYNAMODB_REGION': 'dynamodb_region',
            'DYNAMODB_ENDPOINT_URL': 'dynamodb_endpoint_url',
            'MCP_SERVER_PATH': 'mcp_server_path',
            'MCP_SERVER_ARGS': 'mcp_server_args',
            'MAX_PAGES': 'max_pages',
            'PROMPTS_DIR': 'prompts_dir',
        }
        attr_name = name_mapping.get(name, name.lower())
        return getattr(config, attr_name)
    
    @classmethod
    def __getattr__(cls, name: str):
        """Get configuration value"""
        return cls._get_attr(name)
    
    @classmethod
    def validate(cls):
        """Validate required configuration"""
        try:
            _get_config()  # This will raise validation errors if invalid
            return True
        except Exception as e:
            raise ValueError(f"Configuration error: {e}")

