"""
Use case: Query blog posts
"""
from typing import List
import logging

from ports.repositories.blog_post_repository import BlogPostRepository
from domain.entities.blog_post import BlogPost

logger = logging.getLogger(__name__)


class QueryPostsUseCase:
    """Use case for querying blog posts"""
    
    def __init__(self, repository: BlogPostRepository):
        self.repository = repository
    
    def search(self, query: str, limit: int = 10) -> List[BlogPost]:
        """Search posts by semantic similarity"""
        return self.repository.search(query, limit)
    
    def find_by_page(self, page_number: int) -> List[BlogPost]:
        """Find posts by page number"""
        return self.repository.find_by_page(page_number)
    
    def find_by_url(self, url: str) -> BlogPost:
        """Find post by URL"""
        return self.repository.find_by_url(url)
    
    def find_all(self) -> List[BlogPost]:
        """Get all posts"""
        return self.repository.find_all()

