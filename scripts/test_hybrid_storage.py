"""
Test hybrid storage with DynamoDB and ChromaDB
"""
import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from pathlib import Path
project_root = Path(__file__).parent.parent  # Go up one level from scripts/
sys.path.insert(0, str(project_root))

print("=" * 60)
print("Testing Hybrid Storage (DynamoDB + ChromaDB)")
print("=" * 60)

# Step 1: Load posts from data directory
print("\n[Step 1] Loading posts from data/raw/...")
from infrastructure.adapters.scrapers.data_storage import DataStorage

data_storage = DataStorage(data_dir="data/raw")
posts = data_storage.load_all_posts()

print(f"[OK] Loaded {len(posts)} posts")
if not posts:
    print("[ERROR] No posts found. Please scrape posts first.")
    sys.exit(1)

# Step 2: Initialize repositories
print("\n[Step 2] Initializing repositories...")

try:
    from infrastructure.adapters.database.dynamodb_repository import DynamoDBRepository
    from infrastructure.adapters.database.chromadb_repository import ChromaDBRepository
    from infrastructure.adapters.database.hybrid_repository import HybridRepository
    from infrastructure.config.config import Config
    
    # Initialize DynamoDB repository
    print("  Initializing DynamoDB...")
    dynamodb_repo = DynamoDBRepository(
        table_name=Config.DYNAMODB_TABLE_NAME if hasattr(Config, 'DYNAMODB_TABLE_NAME') else "blog-posts",
        region_name=Config.DYNAMODB_REGION if hasattr(Config, 'DYNAMODB_REGION') else "us-east-1",
        endpoint_url=Config.DYNAMODB_ENDPOINT_URL if hasattr(Config, 'DYNAMODB_ENDPOINT_URL') else None
    )
    print("  [OK] DynamoDB repository ready")
    
    # Initialize ChromaDB repository
    print("  Initializing ChromaDB...")
    chromadb_repo = ChromaDBRepository(
        persist_directory="chroma_db",
        embedding_model="all-MiniLM-L6-v2"
    )
    print("  [OK] ChromaDB repository ready")
    
    # Initialize hybrid repository
    hybrid_repo = HybridRepository(dynamodb_repo, chromadb_repo)
    print("  [OK] Hybrid repository ready")
    
except Exception as e:
    print(f"  [ERROR] Error initializing repositories: {e}")
    print("\nNote: Make sure you have:")
    print("  1. AWS credentials configured (for DynamoDB)")
    print("  2. boto3 installed: poetry add boto3")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Step 3: Save posts to both repositories
print("\n[Step 3] Saving posts to both DynamoDB and ChromaDB...")
print("This may take a moment...")

try:
    # Save a small batch first to test
    test_posts = posts[:5]
    print(f"  Testing with {len(test_posts)} posts first...")
    hybrid_repo.save_all(test_posts)
    print(f"  [OK] Test batch saved successfully")
    
    # Ask if user wants to save all
    print(f"\n  Ready to save all {len(posts)} posts?")
    print("  (This will write to both DynamoDB and ChromaDB)")
    response = input("  Continue? (y/n): ").strip().lower()
    
    if response == 'y':
        hybrid_repo.save_all(posts)
        print(f"  [OK] All {len(posts)} posts saved to both repositories")
    else:
        print("  [SKIPPED] Saving all posts cancelled")
        print("  You can run this again later to save all posts")
        
except Exception as e:
    print(f"  [ERROR] Error saving posts: {e}")
    import traceback
    traceback.print_exc()

# Step 4: Test queries
print("\n" + "=" * 60)
print("[Step 4] Testing Queries")
print("=" * 60)

if len(posts) > 0:
    # Test DynamoDB queries
    print("\nTesting DynamoDB queries:")
    test_url = posts[0].url
    found_post = hybrid_repo.find_by_url(test_url)
    if found_post:
        print(f"  [OK] Found post by URL: {found_post.title}")
    else:
        print(f"  [WARNING] Post not found by URL")
    
    page_posts = hybrid_repo.find_by_page(1)
    print(f"  [OK] Found {len(page_posts)} posts on page 1")
    
    # Test ChromaDB search
    print("\nTesting ChromaDB semantic search:")
    search_results = hybrid_repo.search("ayrılık", limit=5)
    print(f"  [OK] Found {len(search_results)} posts matching 'ayrılık'")
    if search_results:
        print(f"  First result: {search_results[0].title}")

print("\n" + "=" * 60)
print("Hybrid storage test completed!")
print("=" * 60)
print("\nBenefits of using both:")
print("  - DynamoDB: Fast structured queries, scalable, managed")
print("  - ChromaDB: Semantic search, similarity matching")
print("  - Together: Best of both worlds!")

