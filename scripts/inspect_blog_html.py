"""
Inspect the blog HTML structure to understand how posts are organized
"""
import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import requests
from bs4 import BeautifulSoup
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent  # Go up one level from scripts/
sys.path.insert(0, str(project_root))

print("=" * 60)
print("Blog HTML Structure Inspector")
print("=" * 60)

blog_url = "https://www.opinionpickle.com"

print(f"\nFetching: {blog_url}")

try:
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    })
    
    response = session.get(blog_url, timeout=10)
    response.raise_for_status()
    
    print(f"[OK] Successfully fetched page (Status: {response.status_code})")
    print(f"Content length: {len(response.content)} bytes")
    
    soup = BeautifulSoup(response.content, 'lxml')
    
    # Save HTML to file for inspection
    html_file = project_root / "blog_page_sample.html"
    with open(html_file, 'w', encoding='utf-8') as f:
        f.write(soup.prettify())
    print(f"\n[OK] Saved HTML to: {html_file}")
    
    # Look for common post containers
    print("\n" + "=" * 60)
    print("Looking for post containers...")
    print("=" * 60)
    
    # Check for articles
    articles = soup.find_all('article')
    print(f"\nFound {len(articles)} <article> elements")
    if articles:
        print("First article structure:")
        print(f"  Classes: {articles[0].get('class', [])}")
        print(f"  ID: {articles[0].get('id', 'None')}")
        print(f"  Has h1/h2: {bool(articles[0].find(['h1', 'h2']))}")
        print(f"  Has links: {len(articles[0].find_all('a'))}")
    
    # Check for divs with common post classes
    post_classes = ['post', 'entry', 'blog-post', 'post-item', 'post-wrapper']
    for class_name in post_classes:
        divs = soup.find_all('div', class_=class_name)
        if divs:
            print(f"\nFound {len(divs)} <div> elements with class '{class_name}'")
            if divs:
                print(f"  First div structure:")
                print(f"    Classes: {divs[0].get('class', [])}")
                print(f"    Has h1/h2: {bool(divs[0].find(['h1', 'h2']))}")
                print(f"    Has links: {len(divs[0].find_all('a'))}")
    
    # Look for headings
    print("\n" + "=" * 60)
    print("Looking for headings (h1, h2, h3)...")
    print("=" * 60)
    headings = soup.find_all(['h1', 'h2', 'h3'])
    print(f"Found {len(headings)} headings")
    for i, heading in enumerate(headings[:5], 1):  # Show first 5
        print(f"\n  Heading {i}:")
        print(f"    Tag: {heading.name}")
        print(f"    Text: {heading.get_text(strip=True)[:50]}")
        print(f"    Parent: {heading.parent.name if heading.parent else 'None'}")
        print(f"    Parent classes: {heading.parent.get('class', []) if heading.parent else []}")
    
    # Look for links
    print("\n" + "=" * 60)
    print("Looking for post links...")
    print("=" * 60)
    links = soup.find_all('a', href=True)
    post_links = [a for a in links if '/post' in a['href'] or '/article' in a['href'] or '/blog' in a['href']]
    print(f"Found {len(post_links)} potential post links")
    for i, link in enumerate(post_links[:5], 1):  # Show first 5
        print(f"\n  Link {i}:")
        print(f"    Text: {link.get_text(strip=True)[:50]}")
        print(f"    Href: {link['href']}")
        print(f"    Parent: {link.parent.name if link.parent else 'None'}")
    
    print("\n" + "=" * 60)
    print("Next steps:")
    print("1. Open blog_page_sample.html in a browser to see the structure")
    print("2. Use browser DevTools to inspect the HTML")
    print("3. Update the scraper selectors based on what we find")
    print("=" * 60)
    
except Exception as e:
    print(f"[ERROR] Error: {e}")
    import traceback
    traceback.print_exc()

