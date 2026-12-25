"""
Anthropic LLM service adapter
"""
import os
from typing import List, Dict, Optional
import logging
from anthropic import Anthropic
from sentence_transformers import SentenceTransformer

from ports.llm.llm_service_port import LLMServicePort

logger = logging.getLogger(__name__)


class AnthropicService(LLMServicePort):
    """Anthropic implementation of LLMServicePort"""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "claude-3-opus-20240229", embedding_model: str = "all-MiniLM-L6-v2"):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found")
        
        self.model = model
        self.embedding_model_name = embedding_model
        self.client = Anthropic(api_key=self.api_key)
        # Anthropic doesn't have embeddings API, so we use sentence-transformers
        self.embedding_model = SentenceTransformer(embedding_model)
    
    def chat(self, messages: List[Dict[str, str]], system_prompt: Optional[str] = None) -> str:
        """Send a chat message and get response"""
        try:
            # Convert messages format for Anthropic
            anthropic_messages = []
            for msg in messages:
                anthropic_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
            
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                system=system_prompt or "",
                messages=anthropic_messages
            )
            return response.content[0].text
        except Exception as e:
            logger.error(f"Error calling Anthropic: {e}")
            raise
    
    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text using sentence-transformers"""
        try:
            embedding = self.embedding_model.encode(text)
            return embedding.tolist()
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise

