"""
Data storage utility for saving scraped blog posts
"""
import json
import logging
from pathlib import Path
from typing import List, Dict
from datetime import datetime

from domain.entities.blog_post import BlogPost

logger = logging.getLogger(__name__)


class DataStorage:
    """Utility for storing scraped blog posts to JSON files"""
    
    def __init__(self, data_dir: str = "data/raw"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
    
    def save_post(self, post: BlogPost) -> Path:
        """Save a single post to JSON file"""
        # Create filename from URL or title
        filename = self._generate_filename(post)
        filepath = self.data_dir / filename
        
        # Use Pydantic's model_dump for serialization
        post_data = post.model_dump(exclude_none=True)
        post_data["scraped_at"] = datetime.now().isoformat()
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(post_data, f, indent=2, ensure_ascii=False)
            logger.debug(f"Saved post to {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Error saving post to {filepath}: {e}")
            raise
    
    def save_posts(self, posts: List[BlogPost]) -> List[Path]:
        """Save multiple posts to JSON files"""
        saved_paths = []
        for post in posts:
            try:
                path = self.save_post(post)
                saved_paths.append(path)
            except Exception as e:
                logger.error(f"Error saving post {post.title}: {e}")
        
        logger.info(f"Saved {len(saved_paths)}/{len(posts)} posts to {self.data_dir}")
        return saved_paths
    
    def load_post(self, filepath: Path) -> BlogPost:
        """Load a post from JSON file using Pydantic validation"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Remove scraped_at as it's not part of the model
            data.pop('scraped_at', None)
            
            # Use Pydantic's model_validate for validation
            return BlogPost.model_validate(data)
        except Exception as e:
            logger.error(f"Error loading post from {filepath}: {e}")
            raise
    
    def load_all_posts(self) -> List[BlogPost]:
        """Load all posts from data directory"""
        posts = []
        json_files = list(self.data_dir.glob("*.json"))
        
        for filepath in json_files:
            try:
                post = self.load_post(filepath)
                posts.append(post)
            except Exception as e:
                logger.error(f"Error loading {filepath}: {e}")
        
        logger.info(f"Loaded {len(posts)} posts from {self.data_dir}")
        return posts
    
    def _generate_filename(self, post: BlogPost) -> str:
        """Generate a safe filename from post"""
        # Use URL slug or title
        if post.url:
            # Extract slug from URL
            from urllib.parse import urlparse
            parsed = urlparse(post.url)
            slug = parsed.path.strip('/').replace('/', '_')
            if slug:
                return f"{slug}.json"
        
        # Fallback to title
        safe_title = "".join(c for c in post.title if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_title = safe_title.replace(' ', '_')[:50]  # Limit length
        return f"{safe_title}.json"
    
    def save_batch(self, posts: List[BlogPost], batch_name: str = None) -> Path:
        """Save all posts to a single JSON file (batch)"""
        if batch_name is None:
            batch_name = f"posts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        filepath = self.data_dir / batch_name
        
        # Use Pydantic's model_dump for each post
        posts_data = []
        for post in posts:
            post_dict = post.model_dump(exclude_none=True)
            post_dict["scraped_at"] = datetime.now().isoformat()
            posts_data.append(post_dict)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(posts_data, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved {len(posts)} posts to batch file {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Error saving batch to {filepath}: {e}")
            raise

