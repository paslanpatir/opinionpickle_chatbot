"""
Scrape all pages from the blog
Shows progress as it goes
"""
import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from pathlib import Path
import time

project_root = Path(__file__).parent.parent  # Go up one level from scripts/
sys.path.insert(0, str(project_root))

print("=" * 60)
print("Scraping ALL Pages from OpinionPickle Blog")
print("=" * 60)

# Step 1: Initialize scraper
print("\n[Step 1] Initializing scraper...")
from infrastructure.adapters.scrapers.beautifulsoup_scraper import BeautifulSoupScraper

scraper = BeautifulSoupScraper(base_url="https://www.opinionpickle.com")
print("[OK] Scraper ready")

# Step 2: Scrape all pages (no max_pages limit)
print("\n[Step 2] Starting to scrape all pages...")
print("This may take a few minutes depending on how many pages there are...")
print("Progress will be shown below:\n")

start_time = time.time()
posts = scraper.fetch_all_posts(max_pages=None)  # None = no limit
elapsed_time = time.time() - start_time

print(f"\n[OK] Scraping completed in {elapsed_time:.1f} seconds")
print(f"[OK] Total posts scraped: {len(posts)}")

# Step 3: Show summary
print("\n" + "=" * 60)
print("Summary")
print("=" * 60)

# Count posts per page
from collections import Counter
page_counts = Counter(post.page_number for post in posts)
print(f"\nPosts per page:")
for page_num in sorted(page_counts.keys()):
    print(f"  Page {page_num}: {page_counts[page_num]} posts")

print(f"\nTotal pages: {len(page_counts)}")
print(f"Total posts: {len(posts)}")

# Show sample posts
if posts:
    print("\nSample posts (first 3):")
    for i, post in enumerate(posts[:3], 1):
        print(f"\n  {i}. {post.title}")
        print(f"     URL: {post.url}")
        print(f"     Page: {post.page_number}")

# Step 4: Save all posts
print("\n" + "=" * 60)
print("[Step 3] Saving all posts to data/raw/...")
print("=" * 60)

from infrastructure.adapters.scrapers.data_storage import DataStorage

data_storage = DataStorage(data_dir="data/raw")
saved_paths = data_storage.save_posts(posts)

print(f"[OK] Saved {len(saved_paths)} posts to data/raw/")
print(f"     Files created in: data/raw/")

# Step 5: Verify
print("\n" + "=" * 60)
print("[Step 4] Verifying saved posts...")
print("=" * 60)

loaded_posts = data_storage.load_all_posts()
print(f"[OK] Verified: {len(loaded_posts)} posts can be loaded from data directory")

print("\n" + "=" * 60)
print("SUCCESS! All pages scraped and saved!")
print("=" * 60)
print(f"\nNext steps:")
print("1. Check data/raw/ folder - you should see {len(saved_paths)} JSON files")
print("2. You can now test theme extraction on these posts")
print("3. You can save them to the vector database for searching")

