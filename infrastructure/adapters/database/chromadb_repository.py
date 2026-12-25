"""
ChromaDB repository adapter
"""
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Optional
import logging
import json
from pathlib import Path

from ports.repositories.blog_post_repository import BlogPostRepository
from domain.entities.blog_post import BlogPost

logger = logging.getLogger(__name__)


class ChromaDBRepository(BlogPostRepository):
    """ChromaDB implementation of BlogPostRepository"""
    
    def __init__(self, persist_directory: str = "./chroma_db", embedding_model: str = "all-MiniLM-L6-v2"):
        self.persist_directory = persist_directory
        self.embedding_model = SentenceTransformer(embedding_model)
        
        # Initialize ChromaDB
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name="blog_posts",
            metadata={"hnsw:space": "cosine"}
        )
        
        # Store posts metadata
        self.metadata_file = Path(persist_directory) / "posts_metadata.json"
        self.posts_metadata = self._load_metadata()
    
    def _load_metadata(self) -> dict:
        """Load posts metadata from file"""
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Convert dict to BlogPost entities
                    return {url: self._dict_to_post(post_dict) for url, post_dict in data.items()}
            except Exception as e:
                logger.error(f"Error loading metadata: {e}")
        return {}
    
    def _save_metadata(self):
        """Save posts metadata to file"""
        try:
            self.metadata_file.parent.mkdir(parents=True, exist_ok=True)
            # Convert BlogPost entities to dict
            data = {url: self._post_to_dict(post) for url, post in self.posts_metadata.items()}
            with open(self.metadata_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Error saving metadata: {e}")
    
    def _post_to_dict(self, post: BlogPost) -> dict:
        """Convert BlogPost to dictionary"""
        return {
            'title': post.title,
            'url': post.url,
            'content': post.content,
            'page_number': post.page_number,
            'date': post.date,
            'raw_html': post.raw_html,
            'themes': post.themes
        }
    
    def _dict_to_post(self, post_dict: dict) -> BlogPost:
        """Convert dictionary to BlogPost"""
        return BlogPost(
            title=post_dict.get('title', ''),
            url=post_dict.get('url', ''),
            content=post_dict.get('content', ''),
            page_number=post_dict.get('page_number', 0),
            date=post_dict.get('date'),
            raw_html=post_dict.get('raw_html'),
            themes=post_dict.get('themes', [])
        )
    
    def save(self, post: BlogPost) -> None:
        """Save a blog post"""
        if self.exists(post.url):
            logger.warning(f"Post {post.url} already exists, skipping")
            return
        
        text = post.get_text_for_embedding()
        if not text.strip():
            logger.warning(f"Post {post.url} has no content, skipping")
            return
        
        embedding = self.embedding_model.encode(text).tolist()
        
        self.collection.add(
            ids=[post.url],
            embeddings=[embedding],
            documents=[text],
            metadatas=[{
                'title': post.title,
                'url': post.url,
                'date': post.date or '',
                'page_number': post.page_number
            }]
        )
        
        self.posts_metadata[post.url] = post
        self._save_metadata()
        logger.info(f"Saved post: {post.title}")
    
    def save_all(self, posts: List[BlogPost]) -> None:
        """Save multiple blog posts"""
        if not posts:
            logger.warning("No posts to save")
            return
        
        ids = []
        texts = []
        metadatas = []
        embeddings = []
        
        for post in posts:
            if self.exists(post.url):
                continue
            
            text = post.get_text_for_embedding()
            if not text.strip():
                continue
            
            embedding = self.embedding_model.encode(text).tolist()
            
            ids.append(post.url)
            texts.append(text)
            embeddings.append(embedding)
            metadatas.append({
                'title': post.title,
                'url': post.url,
                'date': post.date or '',
                'page_number': post.page_number
            })
            
            self.posts_metadata[post.url] = post
        
        if ids:
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas
            )
            self._save_metadata()
            logger.info(f"Saved {len(ids)} posts")
    
    def find_by_url(self, url: str) -> Optional[BlogPost]:
        """Find a post by URL"""
        return self.posts_metadata.get(url)
    
    def find_by_page(self, page_number: int) -> List[BlogPost]:
        """Find all posts on a specific page"""
        return [
            post for post in self.posts_metadata.values()
            if post.page_number == page_number
        ]
    
    def find_all(self) -> List[BlogPost]:
        """Get all posts"""
        return list(self.posts_metadata.values())
    
    def search(self, query: str, limit: int = 10) -> List[BlogPost]:
        """Search posts by semantic similarity"""
        query_embedding = self.embedding_model.encode(query).tolist()
        
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=limit
        )
        
        posts = []
        if results['ids'] and len(results['ids'][0]) > 0:
            for i, post_id in enumerate(results['ids'][0]):
                post = self.posts_metadata.get(post_id)
                if post:
                    posts.append(post)
        
        return posts
    
    def exists(self, url: str) -> bool:
        """Check if a post exists"""
        return url in self.posts_metadata

