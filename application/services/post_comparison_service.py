"""
Post comparison service
"""
from typing import List
import logging
import numpy as np
from sentence_transformers import SentenceTransformer

from ports.repositories.blog_post_repository import BlogPostRepository
from domain.entities.blog_post import BlogPost

logger = logging.getLogger(__name__)


class PostComparisonService:
    """Service for comparing blog posts"""
    
    def __init__(self, repository: BlogPostRepository, embedding_model: SentenceTransformer):
        self.repository = repository
        self.embedding_model = embedding_model
    
    def find_most_different_post(self) -> BlogPost:
        """Find the post that is most different from others"""
        all_posts = self.repository.find_all()
        
        if len(all_posts) < 2:
            return all_posts[0] if all_posts else None
        
        # Calculate average embedding
        all_embeddings = []
        for post in all_posts:
            text = post.get_text_for_embedding()
            embedding = self.embedding_model.encode(text)
            all_embeddings.append(embedding)
        
        if not all_embeddings:
            return None
        
        avg_embedding = np.mean(all_embeddings, axis=0)
        
        # Find post with maximum distance from average
        max_distance = -1
        most_different = None
        
        for i, embedding in enumerate(all_embeddings):
            distance = np.linalg.norm(embedding - avg_embedding)
            if distance > max_distance:
                max_distance = distance
                most_different = all_posts[i]
        
        return most_different

