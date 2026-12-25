"""
Theme analysis service
"""
from typing import List, Dict
from collections import Counter, defaultdict
import logging

from ports.repositories.blog_post_repository import BlogPostRepository
from domain.services.theme_extractor import ThemeExtractor
from domain.value_objects.theme import Theme
from domain.entities.blog_post import BlogPost

logger = logging.getLogger(__name__)


class ThemeService:
    """Service for theme analysis"""
    
    def __init__(
        self,
        repository: BlogPostRepository,
        theme_extractor: ThemeExtractor
    ):
        self.repository = repository
        self.theme_extractor = theme_extractor
    
    def get_posts_by_theme(self, theme: str, threshold: float = 0.5) -> List[BlogPost]:
        """Get posts where a specific theme is strong"""
        # Use semantic search to find posts related to the theme
        query = f"posts about {theme} theme"
        results = self.repository.search(query, limit=50)
        
        # Filter by theme strength
        filtered = []
        for post in results:
            if self.theme_extractor.has_strong_theme(post, theme):
                filtered.append(post)
        
        # Also check all posts for explicit theme mentions
        all_posts = self.repository.find_all()
        for post in all_posts:
            if post.has_theme(theme) and post not in filtered:
                filtered.append(post)
        
        return filtered
    
    def get_most_mentioned_themes(self, top_n: int = 10) -> List[Theme]:
        """Get the most frequently mentioned themes"""
        theme_counts = Counter()
        theme_posts = defaultdict(list)
        
        all_posts = self.repository.find_all()
        
        for post in all_posts:
            for theme_name in post.themes:
                theme_counts[theme_name] += 1
                theme_posts[theme_name].append(post.url)
        
        themes = []
        for theme_name, count in theme_counts.most_common(top_n):
            themes.append(Theme(
                name=theme_name,
                count=count,
                post_urls=theme_posts[theme_name]
            ))
        
        return themes
    
    def find_post_page(self, post_title: str) -> int:
        """Find which page a specific post is on"""
        all_posts = self.repository.find_all()
        
        # Try exact match first
        for post in all_posts:
            if post.title.lower() == post_title.lower():
                return post.page_number
        
        # Try partial match
        for post in all_posts:
            if post_title.lower() in post.title.lower():
                return post.page_number
        
        # Try semantic search
        results = self.repository.search(post_title, limit=5)
        if results:
            return results[0].page_number
        
        return -1

