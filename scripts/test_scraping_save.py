"""
Test scraping and saving posts
"""
import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from pathlib import Path
project_root = Path(__file__).parent.parent  # Go up one level from scripts/
sys.path.insert(0, str(project_root))

print("=" * 60)
print("Test: Scraping and Saving Posts")
print("=" * 60)

# Step 1: Scrape posts
print("\n[Step 1] Scraping posts (first page only)...")
from infrastructure.adapters.scrapers.beautifulsoup_scraper import BeautifulSoupScraper

scraper = BeautifulSoupScraper(base_url="https://www.opinionpickle.com")
posts = scraper.fetch_all_posts(max_pages=1)

print(f"[OK] Fetched {len(posts)} posts")

if not posts:
    print("[ERROR] No posts found. Cannot continue.")
    sys.exit(1)

# Show first post
print(f"\nFirst post:")
print(f"  Title: {posts[0].title}")
print(f"  URL: {posts[0].url}")

# Step 2: Save posts
print("\n[Step 2] Saving posts to data/raw/...")
from infrastructure.adapters.scrapers.data_storage import DataStorage

data_storage = DataStorage(data_dir="data/raw")
saved_paths = data_storage.save_posts(posts)

print(f"[OK] Saved {len(saved_paths)} posts to data/raw/")
print(f"  First file: {saved_paths[0].name if saved_paths else 'None'}")

# Step 3: Load posts back
print("\n[Step 3] Loading posts from data/raw/...")
loaded_posts = data_storage.load_all_posts()

print(f"[OK] Loaded {len(loaded_posts)} posts from data directory")

if loaded_posts:
    print(f"\nFirst loaded post:")
    print(f"  Title: {loaded_posts[0].title}")
    print(f"  URL: {loaded_posts[0].url}")
    print(f"  Themes: {loaded_posts[0].themes}")

print("\n" + "=" * 60)
print("SUCCESS! Scraping and saving works!")
print("=" * 60)

