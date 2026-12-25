"""
OpenAI LLM service adapter
"""
import os
from typing import List, Dict, Optional
import logging
from openai import OpenAI

from ports.llm.llm_service_port import LLMServicePort

logger = logging.getLogger(__name__)


class OpenAIService(LLMServicePort):
    """OpenAI implementation of LLMServicePort"""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4", embedding_model: str = "text-embedding-3-small"):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not found")
        
        self.model = model
        self.embedding_model = embedding_model
        self.client = OpenAI(api_key=self.api_key)
    
    def chat(self, messages: List[Dict[str, str]], system_prompt: Optional[str] = None) -> str:
        """Send a chat message and get response"""
        message_list = []
        
        if system_prompt:
            message_list.append({"role": "system", "content": system_prompt})
        
        message_list.extend(messages)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=message_list,
                temperature=0.7
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Error calling OpenAI: {e}")
            raise
    
    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text"""
        try:
            response = self.client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise

