"""
Chatbot service - orchestrates query handling
"""
from typing import Optional
import logging

from ports.llm.llm_service_port import LLMServicePort
from ports.prompts.prompt_manager_port import PromptManagerPort
from application.services.theme_service import ThemeService
from application.services.sentiment_service import SentimentService
from application.services.post_comparison_service import PostComparisonService
from application.use_cases.query_posts_use_case import QueryPostsUseCase

logger = logging.getLogger(__name__)


class ChatbotService:
    """Service for handling chatbot queries"""
    
    def __init__(
        self,
        llm_service: LLMServicePort,
        prompt_manager: PromptManagerPort,
        theme_service: ThemeService,
        sentiment_service: SentimentService,
        post_comparison_service: PostComparisonService,
        query_use_case: QueryPostsUseCase
    ):
        self.llm_service = llm_service
        self.prompt_manager = prompt_manager
        self.theme_service = theme_service
        self.sentiment_service = sentiment_service
        self.post_comparison_service = post_comparison_service
        self.query_use_case = query_use_case
    
    def answer_query(self, query: str) -> str:
        """Answer a query about blog posts"""
        query_lower = query.lower()
        
        # Try specialized handlers first
        result = (
            self._handle_theme_query(query_lower, query) or
            self._handle_sentiment_query(query_lower) or
            self._handle_post_location_query(query_lower, query) or
            self._handle_different_post_query(query_lower)
        )
        
        if result:
            return result
        
        # Fall back to LLM with context
        context = self._get_context_for_query(query)
        
        # Detect prompt type and get appropriate prompts
        prompt_type = self.prompt_manager.detect_prompt_type(query)
        prompts = self.prompt_manager.get_prompt(prompt_type, context, query)
        
        try:
            return self.llm_service.chat(
                messages=[{"role": "user", "content": prompts["user"]}],
                system_prompt=prompts["system"]
            )
        except Exception as e:
            logger.error(f"Error calling LLM: {e}")
            return f"I encountered an error while processing your query: {str(e)}"
    
    def _get_context_for_query(self, query: str) -> str:
        """Get relevant context from blog posts for the query"""
        relevant_posts = self.query_use_case.search(query, limit=5)
        
        context = "Relevant blog posts:\n"
        for i, post in enumerate(relevant_posts, 1):
            context += f"{i}. {post.title}\n"
            context += f"   URL: {post.url}\n"
            context += f"   Page: {post.page_number}\n"
            context += f"   Content preview: {post.content[:200]}...\n\n"
        
        return context
    
    def _handle_theme_query(self, query_lower: str, original_query: str) -> Optional[str]:
        """Handle theme-related queries"""
        # Check for "theme is strong" pattern
        if "theme is strong" in query_lower or "strong theme" in query_lower:
            from domain.services.theme_extractor import COMMON_THEMES
            for theme in COMMON_THEMES:
                if theme in query_lower:
                    posts = self.theme_service.get_posts_by_theme(theme)
                    if posts:
                        result = f"Found {len(posts)} posts with strong '{theme}' theme:\n\n"
                        for post in posts[:10]:  # Limit to 10
                            result += f"- {post.title} (Page {post.page_number})\n"
                            result += f"  URL: {post.url}\n\n"
                        return result
                    else:
                        return f"No posts found with strong '{theme}' theme."
        
        # Check for "most mentioned themes"
        if "most mentioned" in query_lower or "themes mentioned" in query_lower:
            themes = self.theme_service.get_most_mentioned_themes(top_n=10)
            result = "Most mentioned themes:\n\n"
            for i, theme in enumerate(themes, 1):
                result += f"{i}. {theme.name}: mentioned in {theme.count} posts\n"
            return result
        
        return None
    
    def _handle_sentiment_query(self, query_lower: str) -> Optional[str]:
        """Handle sentiment-related queries"""
        if "sentiment" in query_lower:
            return self.sentiment_service.get_sentiment_summary()
        return None
    
    def _handle_post_location_query(self, query_lower: str, original_query: str) -> Optional[str]:
        """Handle queries about post location/page"""
        if "which page" in query_lower or "in which page" in query_lower:
            # Try to extract post title from query
            post_title = ""
            
            if '"' in original_query:
                start = original_query.find('"') + 1
                end = original_query.find('"', start)
                if end > start:
                    post_title = original_query[start:end]
            else:
                words = original_query.split()
                for i, word in enumerate(words):
                    if word.lower() in ['is', 'post', 'article'] and i + 1 < len(words):
                        post_title = ' '.join(words[i+1:])
                        break
            
            if post_title:
                page = self.theme_service.find_post_page(post_title)
                if page > 0:
                    return f"The post '{post_title}' is on page {page}."
                else:
                    return f"Could not find the post '{post_title}'."
        
        return None
    
    def _handle_different_post_query(self, query_lower: str) -> Optional[str]:
        """Handle queries about most different post"""
        if "most different" in query_lower or "different post" in query_lower:
            post = self.post_comparison_service.find_most_different_post()
            if post:
                return f"The most different post is:\n\nTitle: {post.title}\nURL: {post.url}\nPage: {post.page_number}"
            else:
                return "Could not determine the most different post."
        
        return None
    
    def chat(self):
        """Interactive chat interface"""
        print("Blog Chatbot initialized. Type 'quit' or 'exit' to end the conversation.\n")
        
        while True:
            try:
                query = input("You: ").strip()
                
                if query.lower() in ['quit', 'exit', 'q']:
                    print("Goodbye!")
                    break
                
                if not query:
                    continue
                
                print("\nBot: ", end="")
                response = self.answer_query(query)
                print(response)
                print()
                
            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                logger.error(f"Error in chat: {e}")
                print(f"An error occurred: {str(e)}\n")

