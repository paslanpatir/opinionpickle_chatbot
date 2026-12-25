"""
Simple web scraping test script
Let's test this step by step together!
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent  # Go up one level from scripts/
sys.path.insert(0, str(project_root))

# Fix Windows console encoding
import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 60)
print("Web Scraping Test - Step by Step")
print("=" * 60)

# Step 1: Import the scraper
print("\n[Step 1] Importing scraper...")
try:
    from infrastructure.adapters.scrapers.beautifulsoup_scraper import BeautifulSoupScraper
    print("[OK] Scraper imported successfully")
except Exception as e:
    print(f"[ERROR] Error importing scraper: {e}")
    sys.exit(1)

# Step 2: Initialize the scraper
print("\n[Step 2] Initializing scraper...")
try:
    blog_url = "https://www.opinionpickle.com"
    scraper = BeautifulSoupScraper(base_url=blog_url)
    print(f"[OK] Scraper initialized with URL: {blog_url}")
except Exception as e:
    print(f"[ERROR] Error initializing scraper: {e}")
    sys.exit(1)

# Step 3: Test fetching a single page
print("\n[Step 3] Testing page fetch (first page only)...")
print("This will try to fetch posts from the first page...")
try:
    posts = scraper.fetch_all_posts(max_pages=1)
    print(f"[OK] Fetched {len(posts)} posts from page 1")
    
    if posts:
        print("\nFirst post details:")
        print(f"  Title: {posts[0].title}")
        print(f"  URL: {posts[0].url}")
        print(f"  Page: {posts[0].page_number}")
        print(f"  Content preview: {posts[0].content[:100]}...")
    else:
        print("[WARNING] No posts found. This might mean:")
        print("  - The blog structure is different than expected")
        print("  - The blog is not accessible")
        print("  - We need to adjust the HTML selectors")
        
except Exception as e:
    print(f"[ERROR] Error fetching posts: {e}")
    print("\nThis could be due to:")
    print("  - Network connection issues")
    print("  - Blog structure changes")
    print("  - HTML selector issues")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("Test completed!")
print("=" * 60)

