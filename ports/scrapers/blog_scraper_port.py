"""
Blog scraper port (interface)
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from domain.entities.blog_post import BlogPost


class BlogScraperPort(ABC):
    """Interface for blog scraping"""
    
    @abstractmethod
    def fetch_all_posts(self, max_pages: Optional[int] = None) -> List[BlogPost]:
        """Fetch all blog posts"""
        pass
    
    @abstractmethod
    def fetch_post_content(self, url: str) -> Optional[str]:
        """Fetch full content of a specific post"""
        pass

