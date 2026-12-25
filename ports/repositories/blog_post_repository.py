"""
Blog post repository port (interface)
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from domain.entities.blog_post import BlogPost


class BlogPostRepository(ABC):
    """Repository interface for blog posts"""
    
    @abstractmethod
    def save(self, post: BlogPost) -> None:
        """Save a blog post"""
        pass
    
    @abstractmethod
    def save_all(self, posts: List[BlogPost]) -> None:
        """Save multiple blog posts"""
        pass
    
    @abstractmethod
    def find_by_url(self, url: str) -> Optional[BlogPost]:
        """Find a post by URL"""
        pass
    
    @abstractmethod
    def find_by_page(self, page_number: int) -> List[BlogPost]:
        """Find all posts on a specific page"""
        pass
    
    @abstractmethod
    def find_all(self) -> List[BlogPost]:
        """Get all posts"""
        pass
    
    @abstractmethod
    def search(self, query: str, limit: int = 10) -> List[BlogPost]:
        """Search posts by semantic similarity"""
        pass
    
    @abstractmethod
    def exists(self, url: str) -> bool:
        """Check if a post exists"""
        pass

