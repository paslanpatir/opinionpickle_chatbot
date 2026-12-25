"""
Hybrid repository that uses both DynamoDB and ChromaDB
- DynamoDB: Structured storage and queries
- ChromaDB: Vector search and semantic similarity
"""
from typing import List, Optional
import logging

from ports.repositories.blog_post_repository import BlogPostRepository
from domain.entities.blog_post import BlogPost
from infrastructure.adapters.database.dynamodb_repository import DynamoDBRepository
from infrastructure.adapters.database.chromadb_repository import ChromaDBRepository

logger = logging.getLogger(__name__)


class HybridRepository(BlogPostRepository):
    """Hybrid repository using both DynamoDB and ChromaDB"""
    
    def __init__(
        self,
        dynamodb_repo: DynamoDBRepository,
        chromadb_repo: ChromaDBRepository
    ):
        self.dynamodb = dynamodb_repo
        self.chromadb = chromadb_repo
    
    def save(self, post: BlogPost) -> None:
        """Save to both DynamoDB and ChromaDB"""
        try:
            # Save to DynamoDB (structured storage)
            self.dynamodb.save(post)
            # Save to ChromaDB (vector storage)
            self.chromadb.save(post)
            logger.debug(f"Saved post to both repositories: {post.title}")
        except Exception as e:
            logger.error(f"Error saving post: {e}")
            raise
    
    def save_all(self, posts: List[BlogPost]) -> None:
        """Save all posts to both repositories"""
        if not posts:
            return
        
        try:
            # Save to DynamoDB
            self.dynamodb.save_all(posts)
            # Save to ChromaDB
            self.chromadb.save_all(posts)
            logger.info(f"Saved {len(posts)} posts to both repositories")
        except Exception as e:
            logger.error(f"Error saving posts: {e}")
            raise
    
    def find_by_url(self, url: str) -> Optional[BlogPost]:
        """Find by URL - use DynamoDB (faster for exact lookups)"""
        return self.dynamodb.find_by_url(url)
    
    def find_by_page(self, page_number: int) -> List[BlogPost]:
        """Find by page - use DynamoDB (has GSI for this)"""
        return self.dynamodb.find_by_page(page_number)
    
    def find_all(self) -> List[BlogPost]:
        """Get all posts - use DynamoDB"""
        return self.dynamodb.find_all()
    
    def search(self, query: str, limit: int = 10) -> List[BlogPost]:
        """Semantic search - use ChromaDB (vector search)"""
        return self.chromadb.search(query, limit)
    
    def exists(self, url: str) -> bool:
        """Check existence - use DynamoDB"""
        return self.dynamodb.exists(url)

