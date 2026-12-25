"""
Save scraped posts to both DynamoDB and ChromaDB
"""
import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from pathlib import Path
project_root = Path(__file__).parent.parent  # Go up one level from scripts/
sys.path.insert(0, str(project_root))

print("=" * 60)
print("Saving Posts to DynamoDB and ChromaDB")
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

# Step 2: Initialize repositories
print("\n[Step 2] Initializing repositories...")

try:
    from infrastructure.adapters.database.dynamodb_repository import DynamoDBRepository
    from infrastructure.adapters.database.chromadb_repository import ChromaDBRepository
    from infrastructure.adapters.database.hybrid_repository import HybridRepository
    from infrastructure.config.config import Config
    
    # DynamoDB
    print("  Initializing DynamoDB...")
    try:
        dynamodb_repo = DynamoDBRepository(
            table_name=getattr(Config, 'DYNAMODB_TABLE_NAME', 'blog-posts'),
            region_name=getattr(Config, 'DYNAMODB_REGION', 'us-east-1'),
            endpoint_url=getattr(Config, 'DYNAMODB_ENDPOINT_URL', None)
        )
        print("  [OK] DynamoDB ready")
        dynamodb_available = True
    except Exception as e:
        print(f"  [WARNING] DynamoDB not available: {e}")
        print("  [INFO] Will use ChromaDB only")
        dynamodb_repo = None
        dynamodb_available = False
    
    # ChromaDB
    print("  Initializing ChromaDB...")
    chromadb_repo = ChromaDBRepository(
        persist_directory="chroma_db",
        embedding_model="all-MiniLM-L6-v2"
    )
    print("  [OK] ChromaDB ready")
    
    # Hybrid or ChromaDB only
    if dynamodb_available:
        repository = HybridRepository(dynamodb_repo, chromadb_repo)
        print("  [OK] Using hybrid repository (DynamoDB + ChromaDB)")
    else:
        repository = chromadb_repo
        print("  [OK] Using ChromaDB only")
        
except Exception as e:
    print(f"  [ERROR] Error initializing repositories: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Step 3: Save posts
print("\n[Step 3] Saving posts...")
print(f"This will save {len(posts)} posts to the database(s)...")

try:
    repository.save_all(posts)
    print(f"[OK] Successfully saved {len(posts)} posts")
    
    if dynamodb_available:
        print("  - Saved to DynamoDB")
    print("  - Saved to ChromaDB")
    
except Exception as e:
    print(f"[ERROR] Error saving posts: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Step 4: Verify
print("\n[Step 4] Verifying saved posts...")

try:
    # Test DynamoDB query
    if dynamodb_available:
        test_url = posts[0].url
        found = repository.find_by_url(test_url)
        if found:
            print(f"  [OK] DynamoDB: Found post by URL: {found.title}")
        else:
            print(f"  [WARNING] DynamoDB: Post not found")
    
    # Test ChromaDB search
    search_results = repository.search("ayrılık", limit=3)
    print(f"  [OK] ChromaDB: Found {len(search_results)} posts matching 'ayrılık'")
    
    # Count total
    all_posts = repository.find_all()
    print(f"  [OK] Total posts in database: {len(all_posts)}")
    
except Exception as e:
    print(f"  [WARNING] Error during verification: {e}")

print("\n" + "=" * 60)
print("SUCCESS! Posts saved to database(s)")
print("=" * 60)
print("\nYou can now:")
print("1. Query posts by URL (DynamoDB)")
print("2. Query posts by page (DynamoDB)")
print("3. Search posts semantically (ChromaDB)")
print("4. Use the chatbot to ask questions!")

