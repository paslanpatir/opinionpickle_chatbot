"""
BeautifulSoup-based blog scraper adapter
"""
import requests
from bs4 import BeautifulSoup
from typing import List, Optional
import logging
from urllib.parse import urljoin

from ports.scrapers.blog_scraper_port import BlogScraperPort
from domain.entities.blog_post import BlogPost

logger = logging.getLogger(__name__)


class BeautifulSoupScraper(BlogScraperPort):
    """BeautifulSoup implementation of BlogScraperPort"""
    
    def __init__(self, base_url: str = "https://www.opinionpickle.com"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def fetch_page(self, url: str) -> Optional[BeautifulSoup]:
        """Fetch and parse a single page"""
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            return BeautifulSoup(response.content, 'lxml')
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return None
    
    def extract_post_from_element(self, element, page_number: int) -> Optional[BlogPost]:
        """Extract post data from a blog post element"""
        try:
            # Try multiple strategies to find title
            title_elem = None
            title = None
            
            # Strategy 1: Look for h3 in entry-header (common WordPress pattern)
            header = element.find('header', class_='entry-header')
            if header:
                title_elem = header.find('h3') or header.find('h2') or header.find('h1')
            
            # Strategy 2: Look for h1, h2, h3 directly in element
            if not title_elem:
                title_elem = element.find('h1') or element.find('h2') or element.find('h3')
            
            # Strategy 3: Look for title link
            if not title_elem:
                title_elem = element.find('a', class_='title') or element.find('a', class_='entry-title-link')
            
            if title_elem:
                title = title_elem.get_text(strip=True)
            
            # Find the post URL
            link = None
            
            # Strategy 1: Title element might be a link
            if title_elem and title_elem.name == 'a':
                link = title_elem.get('href')
            
            # Strategy 2: Look for link in header
            if not link and header:
                link_elem = header.find('a')
                if link_elem:
                    link = link_elem.get('href')
            
            # Strategy 3: Look for any link in the article
            if not link:
                link_elem = element.find('a', href=True)
                if link_elem:
                    href = link_elem.get('href')
                    # Make sure it's a post link, not a category/tag link
                    if href and ('/post' in href or '/blog' in href or href.startswith(self.base_url)):
                        link = href
            
            if link and not link.startswith('http'):
                link = urljoin(self.base_url, link)
            
            # If we still don't have a title or link, skip this element
            if not title or not link:
                return None
            
            # Extract content/preview
            content_elem = (
                element.find('div', class_='entry-content') or
                element.find('div', class_='post-content') or
                element.find('div', class_='excerpt') or
                element.find('p', class_='excerpt') or
                element.find('p')
            )
            content = content_elem.get_text(strip=True) if content_elem else ""
            
            # Extract date if available
            date_elem = (
                element.find('time') or
                element.find('span', class_='date') or
                element.find('span', class_='published') or
                element.find('div', class_='entry-date')
            )
            date = None
            if date_elem:
                date = date_elem.get('datetime') or date_elem.get_text(strip=True)
            
            return BlogPost(
                title=title,
                url=link,
                content=content,
                page_number=page_number,
                date=date,
                raw_html=str(element)
            )
        except Exception as e:
            logger.error(f"Error extracting post: {e}")
            return None
    
    def fetch_all_posts(self, max_pages: Optional[int] = None) -> List[BlogPost]:
        """Fetch all blog posts across all pages"""
        posts = []
        page = 1
        
        while True:
            if max_pages and page > max_pages:
                break
            
            # Try different common pagination patterns
            page_urls = [
                f"{self.base_url}/page/{page}",
                f"{self.base_url}/?paged={page}",
                f"{self.base_url}/page/{page}/",
            ]
            
            if page == 1:
                page_urls.insert(0, self.base_url)
            
            soup = None
            for url in page_urls:
                soup = self.fetch_page(url)
                if soup:
                    break
            
            if not soup:
                logger.info(f"No more pages found at page {page}")
                break
            
            # Find post elements - prioritize article tags
            post_elements = soup.find_all('article')
            
            # Fallback to other common patterns if no articles found
            if not post_elements:
                post_elements = (
                    soup.find_all('div', class_='post') or
                    soup.find_all('div', class_='entry') or
                    soup.find_all('div', class_='blog-post')
                )
            
            if not post_elements:
                logger.info(f"No posts found on page {page}")
                break
            
            page_posts = []
            for elem in post_elements:
                post = self.extract_post_from_element(elem, page)
                if post:
                    page_posts.append(post)
            
            if not page_posts:
                logger.info(f"No valid posts extracted from page {page}")
                break
            
            posts.extend(page_posts)
            logger.info(f"Fetched {len(page_posts)} posts from page {page}")
            
            # Check if there's a next page
            next_link = soup.find('a', class_='next') or soup.find('a', string=lambda x: x and 'next' in x.lower())
            if not next_link:
                break
            
            page += 1
        
        logger.info(f"Total posts fetched: {len(posts)}")
        return posts
    
    def fetch_post_content(self, url: str) -> Optional[str]:
        """Fetch full content of a specific post"""
        soup = self.fetch_page(url)
        if not soup:
            return None
        
        # Try to find main content area
        content_selectors = [
            'article',
            '.post-content',
            '.entry-content',
            '.post-body',
            'main',
            '#content'
        ]
        
        for selector in content_selectors:
            content_elem = soup.select_one(selector)
            if content_elem:
                # Remove script and style elements
                for script in content_elem(["script", "style"]):
                    script.decompose()
                return content_elem.get_text(separator='\n', strip=True)
        
        return None

