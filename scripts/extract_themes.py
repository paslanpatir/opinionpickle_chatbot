"""
Extract themes from scraped blog posts
"""
import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from pathlib import Path
from collections import Counter

project_root = Path(__file__).parent.parent  # Go up one level from scripts/
sys.path.insert(0, str(project_root))

print("=" * 60)
print("Theme Extraction from Blog Posts")
print("=" * 60)

# Step 1: Load posts
print("\n[Step 1] Loading posts from data/raw/...")
from infrastructure.adapters.scrapers.data_storage import DataStorage

data_storage = DataStorage(data_dir="data/raw")
posts = data_storage.load_all_posts()

print(f"[OK] Loaded {len(posts)} posts")

if not posts:
    print("[ERROR] No posts found. Please scrape posts first.")
    sys.exit(1)

# Step 2: Initialize theme extractor
print("\n[Step 2] Initializing theme extractor...")
from domain.services.theme_extractor import ThemeExtractor

theme_extractor = ThemeExtractor()
print("[OK] Theme extractor ready")

# Step 3: Extract themes from each post
print("\n[Step 3] Extracting themes from posts...")
print("This will analyze each post for common themes...\n")

posts_with_themes = 0
all_themes = Counter()

for i, post in enumerate(posts, 1):
    themes = theme_extractor.extract_themes(post)
    if themes:
        posts_with_themes += 1
        for theme in themes:
            all_themes[theme] += 1
    
    # Show progress every 10 posts
    if i % 10 == 0:
        print(f"  Processed {i}/{len(posts)} posts...")

print(f"\n[OK] Theme extraction completed")
print(f"     Posts with themes: {posts_with_themes}/{len(posts)}")

# Step 4: Show theme statistics
print("\n" + "=" * 60)
print("Theme Statistics")
print("=" * 60)

if all_themes:
    print(f"\nTotal unique themes found: {len(all_themes)}")
    print(f"\nMost common themes:")
    for theme, count in all_themes.most_common(15):
        percentage = (count / len(posts)) * 100
        print(f"  {theme:20s}: {count:3d} posts ({percentage:5.1f}%)")
else:
    print("\n[WARNING] No themes found. This might mean:")
    print("  - The theme list needs to be updated")
    print("  - Posts don't contain the common themes we're looking for")

# Step 5: Show sample posts with themes
print("\n" + "=" * 60)
print("Sample Posts with Themes")
print("=" * 60)

posts_with_themes_list = [p for p in posts if p.themes]
if posts_with_themes_list:
    print(f"\nShowing first 5 posts with themes:")
    for i, post in enumerate(posts_with_themes_list[:5], 1):
        print(f"\n  {i}. {post.title}")
        print(f"     Themes: {', '.join(post.themes)}")
        print(f"     URL: {post.url}")
else:
    print("\n[WARNING] No posts have themes extracted yet")

# Step 6: Save posts with themes
print("\n" + "=" * 60)
print("[Step 4] Saving posts with themes...")
print("=" * 60)

# Save updated posts (with themes) back to data directory
saved_count = 0
for post in posts:
    if post.themes:  # Only save if themes were found
        try:
            data_storage.save_post(post)
            saved_count += 1
        except Exception as e:
            print(f"  [WARNING] Could not save {post.title}: {e}")

print(f"[OK] Saved {saved_count} posts with themes")

# Step 7: Show theme distribution by page
print("\n" + "=" * 60)
print("Theme Distribution by Page")
print("=" * 60)

from collections import defaultdict
themes_by_page = defaultdict(Counter)

for post in posts:
    if post.themes:
        for theme in post.themes:
            themes_by_page[post.page_number][theme] += 1

for page_num in sorted(themes_by_page.keys()):
    print(f"\nPage {page_num}:")
    page_themes = themes_by_page[page_num]
    for theme, count in page_themes.most_common(5):
        print(f"  {theme}: {count} posts")

print("\n" + "=" * 60)
print("SUCCESS! Theme extraction completed!")
print("=" * 60)
print(f"\nSummary:")
print(f"  Total posts analyzed: {len(posts)}")
print(f"  Posts with themes: {posts_with_themes}")
print(f"  Unique themes found: {len(all_themes)}")
print(f"  Most common theme: {all_themes.most_common(1)[0][0] if all_themes else 'None'} ({all_themes.most_common(1)[0][1] if all_themes else 0} posts)")

