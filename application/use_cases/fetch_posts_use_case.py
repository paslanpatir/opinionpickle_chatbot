"""
Use case: Fetch blog posts
"""
from typing import List, Optional
import logging

from ports.scrapers.blog_scraper_port import BlogScraperPort
from ports.repositories.blog_post_repository import BlogPostRepository
from domain.services.theme_extractor import ThemeExtractor
from infrastructure.adapters.scrapers.data_storage import DataStorage

logger = logging.getLogger(__name__)


class FetchPostsUseCase:
    """Use case for fetching and storing blog posts"""
    
    def __init__(
        self,
        scraper: BlogScraperPort,
        repository: BlogPostRepository,
        theme_extractor: ThemeExtractor,
        data_storage: Optional[DataStorage] = None
    ):
        self.scraper = scraper
        self.repository = repository
        self.theme_extractor = theme_extractor
        self.data_storage = data_storage or DataStorage()
    
    def execute(self, force_refresh: bool = False, max_pages: Optional[int] = None) -> int:
        """Execute the use case"""
        # Check if we already have posts
        existing_posts = self.repository.find_all()
        
        if existing_posts and not force_refresh:
            logger.info(f"Found {len(existing_posts)} existing posts. Use force_refresh=True to fetch new posts.")
            return len(existing_posts)
        
        # Fetch posts from blog
        logger.info("Fetching posts from blog...")
        posts = self.scraper.fetch_all_posts(max_pages=max_pages)
        
        if not posts:
            logger.warning("No posts fetched. Check the blog URL and HTML structure.")
            return 0
        
        # Extract themes from posts
        for post in posts:
            self.theme_extractor.extract_themes(post)
        
        # Save posts to data directory (raw JSON)
        try:
            self.data_storage.save_posts(posts)
            logger.info(f"Saved {len(posts)} posts to data directory")
        except Exception as e:
            logger.warning(f"Error saving posts to data directory: {e}")
        
        # Save posts to repository (vector database)
        logger.info(f"Processing {len(posts)} posts...")
        self.repository.save_all(posts)
        
        return len(posts)

