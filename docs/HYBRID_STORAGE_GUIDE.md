# Hybrid Storage Guide (DynamoDB + ChromaDB)

This project uses a **hybrid storage approach** combining:
- **DynamoDB**: Fast structured queries (by URL, by page)
- **ChromaDB**: Semantic/vector search for finding similar posts

## Setup

### 1. Install Dependencies

```bash
pip install boto3
# or if using Poetry:
poetry add boto3
```

### 2. Configure AWS Credentials

You have two options:

**Option A: Environment Variables**
```bash
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_DEFAULT_REGION=us-east-1
```

**Option B: AWS CLI**
```bash
aws configure
```

### 3. Configure DynamoDB Settings (Optional)

Add to your `.env` file:
```env
DYNAMODB_TABLE_NAME=blog-posts
DYNAMODB_REGION=us-east-1
# For local DynamoDB (DynamoDB Local):
# DYNAMODB_ENDPOINT_URL=http://localhost:8000
```

## How It Works

### Hybrid Repository

The `HybridRepository` automatically:
- **Saves** posts to both DynamoDB and ChromaDB
- **Routes queries** to the appropriate database:
  - `find_by_url()` → DynamoDB (fast exact lookup)
  - `find_by_page()` → DynamoDB (structured query)
  - `search()` → ChromaDB (semantic search)
  - `find_all()` → DynamoDB (get all posts)

### Fallback Behavior

If DynamoDB is not available (no credentials, connection error, etc.):
- The system automatically falls back to **ChromaDB only**
- All functionality still works, but structured queries may be slower
- You'll see a warning in the logs

## Usage

### Save Posts to Both Databases

```bash
python save_to_databases.py
```

This script:
1. Loads posts from `data/raw/`
2. Saves them to DynamoDB (if available)
3. Saves them to ChromaDB
4. Verifies the save operation

### Using in Code

The `main.py` automatically uses the hybrid repository:

```python
# DynamoDB + ChromaDB (if DynamoDB available)
repository = HybridRepository(dynamodb_repo, chromadb_repo)

# Or ChromaDB only (if DynamoDB unavailable)
repository = chromadb_repo
```

### Query Examples

```python
# Fast lookup by URL (DynamoDB)
post = repository.find_by_url("https://www.opinionpickle.com/post-123")

# Find all posts on page 5 (DynamoDB)
posts = repository.find_by_page(5)

# Semantic search (ChromaDB)
similar_posts = repository.search("ayrılık teması", limit=10)
```

## Local Development

For local testing without AWS, you can use **DynamoDB Local**:

1. Download DynamoDB Local: https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.html

2. Run DynamoDB Local:
```bash
java -Djava.library.path=./DynamoDBLocal_lib -jar DynamoDBLocal.jar -sharedDb
```

3. Set endpoint in `.env`:
```env
DYNAMODB_ENDPOINT_URL=http://localhost:8000
```

## Benefits

✅ **Best of both worlds**:
- Fast structured queries (DynamoDB)
- Powerful semantic search (ChromaDB)

✅ **Automatic fallback**:
- Works even if DynamoDB is unavailable
- No code changes needed

✅ **Scalable**:
- DynamoDB handles large datasets efficiently
- ChromaDB provides semantic search capabilities

## Troubleshooting

### "Could not initialize DynamoDB"
- Check AWS credentials are set
- Verify region is correct
- Check network connectivity

### "Table does not exist"
- The repository will auto-create the table
- Make sure you have DynamoDB permissions

### "No posts found"
- Run `python save_to_databases.py` first
- Or scrape posts: `python scripts/scrape_all_pages.py`

