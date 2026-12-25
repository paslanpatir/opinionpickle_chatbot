"""
LLM service port (interface)
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Optional


class LLMServicePort(ABC):
    """Interface for LLM services"""
    
    @abstractmethod
    def chat(self, messages: List[Dict[str, str]], system_prompt: Optional[str] = None) -> str:
        """Send a chat message and get response"""
        pass
    
    @abstractmethod
    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text"""
        pass

