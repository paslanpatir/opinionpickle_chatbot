"""
Prompt manager port (interface)
"""
from abc import ABC, abstractmethod
from typing import Dict, Optional


class PromptManagerPort(ABC):
    """Interface for prompt management"""
    
    @abstractmethod
    def get_system_prompt(self, prompt_type: str = "default") -> str:
        """Get system prompt for a specific type"""
        pass
    
    @abstractmethod
    def get_user_prompt_template(self, prompt_type: str = "default") -> str:
        """Get user prompt template for a specific type"""
        pass
    
    @abstractmethod
    def format_user_prompt(self, prompt_type: str, context: str, query: str) -> str:
        """Format user prompt with context and query"""
        pass
    
    @abstractmethod
    def detect_prompt_type(self, query: str) -> str:
        """Detect which prompt type to use based on query"""
        pass
    
    @abstractmethod
    def get_prompt(self, prompt_type: str, context: str, query: str) -> Dict[str, str]:
        """Get complete prompt (system + user) for a query"""
        pass
    
    @abstractmethod
    def reload_prompts(self) -> None:
        """Reload prompts from storage (useful for hot-reloading)"""
        pass

