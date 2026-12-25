# DynamoDB Setup Guide

This project uses both DynamoDB and ChromaDB for storing blog posts:
- **DynamoDB**: Structured storage, fast queries by URL/page, scalable
- **ChromaDB**: Vector embeddings for semantic search

## Prerequisites

1. **AWS Account** with DynamoDB access
2. **AWS Credentials** configured (one of):
   - AWS CLI configured: `aws configure`
   - Environment variables: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`
   - IAM role (if running on EC2/Lambda)
   - `~/.aws/credentials` file

## Installation

Add boto3 to your project:
```bash
poetry add boto3
# or
pip install boto3
```

## Configuration

Add to your `.env` file:
```env
# DynamoDB Configuration
DYNAMODB_TABLE_NAME=blog-posts
DYNAMODB_REGION=us-east-1

# Optional: For local DynamoDB testing
# DYNAMODB_ENDPOINT_URL=http://localhost:8000
```

## Table Structure

The DynamoDB table will be created automatically with:
- **Primary Key**: `url` (String) - Post URL
- **Global Secondary Index**: `page-number-index` on `page_number` (Number)
- **Attributes**: title, content, page_number, date, themes, raw_html

## Usage

### Using Hybrid Repository (Recommended)

```python
from infrastructure.adapters.database.dynamodb_repository import DynamoDBRepository
from infrastructure.adapters.database.chromadb_repository import ChromaDBRepository
from infrastructure.adapters.database.hybrid_repository import HybridRepository

# Initialize both
dynamodb = DynamoDBRepository(table_name="blog-posts")
chromadb = ChromaDBRepository(persist_directory="./chroma_db")

# Use hybrid repository
repository = HybridRepository(dynamodb, chromadb)

# Save posts (saves to both)
repository.save_all(posts)

# Query by URL (uses DynamoDB)
post = repository.find_by_url("https://...")

# Semantic search (uses ChromaDB)
results = repository.search("ayrılık", limit=10)
```

### Using DynamoDB Only

```python
from infrastructure.adapters.database.dynamodb_repository import DynamoDBRepository

repository = DynamoDBRepository(table_name="blog-posts")
repository.save_all(posts)

# Fast structured queries
post = repository.find_by_url(url)
page_posts = repository.find_by_page(1)
all_posts = repository.find_all()
```

## Local DynamoDB (For Testing)

If you want to test locally without AWS:

1. **Install DynamoDB Local**:
   ```bash
   # Download from AWS or use Docker
   docker run -p 8000:8000 amazon/dynamodb-local
   ```

2. **Set endpoint in .env**:
   ```env
   DYNAMODB_ENDPOINT_URL=http://localhost:8000
   ```

3. **Use as normal** - the repository will connect to local DynamoDB

## Cost Considerations

- **DynamoDB On-Demand**: Pay per request (good for variable workloads)
- **ChromaDB**: Free (local) or self-hosted
- **Hybrid Approach**: Use DynamoDB for structured queries, ChromaDB for vector search

## Benefits of Hybrid Approach

1. **DynamoDB**:
   - Fast exact lookups (by URL)
   - Scalable to millions of posts
   - Managed service (no maintenance)
   - Good for structured queries (by page, date, etc.)

2. **ChromaDB**:
   - Semantic similarity search
   - "Find similar posts" functionality
   - LLM/RAG optimized

3. **Together**:
   - Best of both worlds
   - Use the right tool for each query type

## Testing

Run the test script:
```bash
python test_hybrid_storage.py
```

This will:
1. Load posts from `data/raw/`
2. Initialize both repositories
3. Save posts to both
4. Test queries on both

