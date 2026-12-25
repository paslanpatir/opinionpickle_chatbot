"""
JSON-based prompt manager adapter
"""
import json
import logging
from pathlib import Path
from typing import Dict, Optional
import re

from ports.prompts.prompt_manager_port import PromptManagerPort

logger = logging.getLogger(__name__)


class JSONPromptManager(PromptManagerPort):
    """JSON file-based implementation of PromptManagerPort"""
    
    def __init__(self, prompts_dir: str = "prompts/templates"):
        self.prompts_dir = Path(prompts_dir)
        self.system_prompts: Dict[str, Dict] = {}
        self.query_handlers: Dict[str, Dict] = {}
        self._load_prompts()
    
    def _load_prompts(self):
        """Load prompts from JSON files"""
        try:
            # Load system prompts
            system_prompts_file = self.prompts_dir / "system_prompts.json"
            if system_prompts_file.exists():
                with open(system_prompts_file, 'r', encoding='utf-8') as f:
                    self.system_prompts = json.load(f)
                logger.info(f"Loaded {len(self.system_prompts)} system prompt types")
            else:
                logger.warning(f"System prompts file not found: {system_prompts_file}")
                self.system_prompts = self._get_default_prompts()
            
            # Load query handlers
            query_handlers_file = self.prompts_dir / "query_handlers.json"
            if query_handlers_file.exists():
                with open(query_handlers_file, 'r', encoding='utf-8') as f:
                    handlers_data = json.load(f)
                    self.query_handlers = handlers_data
                logger.info(f"Loaded {len(self.query_handlers)} query handler types")
            else:
                logger.warning(f"Query handlers file not found: {query_handlers_file}")
                self.query_handlers = {}
        except Exception as e:
            logger.error(f"Error loading prompts: {e}")
            self.system_prompts = self._get_default_prompts()
            self.query_handlers = {}
    
    def _get_default_prompts(self) -> Dict:
        """Get default prompts if file loading fails"""
        return {
            "default": {
                "system": "You are a helpful assistant that answers questions about blog posts from opinionpickle.com.",
                "user_template": "Context about blog posts:\n{context}\n\nUser question: {query}\n\nPlease answer the question based on the context provided."
            }
        }
    
    def get_system_prompt(self, prompt_type: str = "default") -> str:
        """Get system prompt for a specific type"""
        prompt_data = self.system_prompts.get(prompt_type, self.system_prompts.get("default", {}))
        return prompt_data.get("system", "")
    
    def get_user_prompt_template(self, prompt_type: str = "default") -> str:
        """Get user prompt template for a specific type"""
        prompt_data = self.system_prompts.get(prompt_type, self.system_prompts.get("default", {}))
        return prompt_data.get("user_template", "{context}\n\n{query}")
    
    def format_user_prompt(self, prompt_type: str, context: str, query: str) -> str:
        """Format user prompt with context and query"""
        template = self.get_user_prompt_template(prompt_type)
        return template.format(context=context, query=query)
    
    def detect_prompt_type(self, query: str) -> str:
        """Detect which prompt type to use based on query"""
        query_lower = query.lower()
        
        # Check query handlers for pattern matching
        for handler_name, handler_data in self.query_handlers.items():
            patterns = handler_data.get("patterns", [])
            for pattern in patterns:
                if pattern in query_lower:
                    prompt_type = handler_data.get("prompt_type", "default")
                    logger.debug(f"Detected prompt type '{prompt_type}' for query: {query[:50]}...")
                    return prompt_type
        
        # Default to default prompt type
        return "default"
    
    def get_prompt(self, prompt_type: str, context: str, query: str) -> Dict[str, str]:
        """Get complete prompt (system + user) for a query"""
        system_prompt = self.get_system_prompt(prompt_type)
        user_prompt = self.format_user_prompt(prompt_type, context, query)
        
        return {
            "system": system_prompt,
            "user": user_prompt
        }
    
    def reload_prompts(self) -> None:
        """Reload prompts from storage (useful for hot-reloading)"""
        logger.info("Reloading prompts from files...")
        self._load_prompts()
        logger.info("Prompts reloaded successfully")
    
    def add_custom_prompt(self, prompt_type: str, system: str, user_template: str) -> None:
        """Add or update a custom prompt type (in-memory only)"""
        self.system_prompts[prompt_type] = {
            "system": system,
            "user_template": user_template
        }
        logger.info(f"Added custom prompt type: {prompt_type}")
    
    def save_prompts(self) -> bool:
        """Save current prompts to file (optional - for runtime modifications)"""
        try:
            system_prompts_file = self.prompts_dir / "system_prompts.json"
            system_prompts_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(system_prompts_file, 'w', encoding='utf-8') as f:
                json.dump(self.system_prompts, f, indent=2, ensure_ascii=False)
            
            logger.info("Prompts saved to file")
            return True
        except Exception as e:
            logger.error(f"Error saving prompts: {e}")
            return False

