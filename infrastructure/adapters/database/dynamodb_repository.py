"""
DynamoDB repository adapter
"""
import boto3
from botocore.exceptions import ClientError
from typing import List, Optional
import logging
import json
from decimal import Decimal

from ports.repositories.blog_post_repository import BlogPostRepository
from domain.entities.blog_post import BlogPost

logger = logging.getLogger(__name__)


class DynamoDBRepository(BlogPostRepository):
    """DynamoDB implementation of BlogPostRepository"""
    
    def __init__(
        self,
        table_name: str = "blog-posts",
        region_name: str = "us-east-1",
        endpoint_url: Optional[str] = None  # For local DynamoDB
    ):
        self.table_name = table_name
        self.dynamodb = boto3.resource(
            'dynamodb',
            region_name=region_name,
            endpoint_url=endpoint_url
        )
        self.table = self.dynamodb.Table(table_name)
        self._ensure_table_exists()
    
    def _ensure_table_exists(self):
        """Ensure the DynamoDB table exists, create if it doesn't"""
        try:
            self.table.load()
            logger.info(f"DynamoDB table '{self.table_name}' exists")
        except ClientError as e:
            if e.response['Error']['Code'] == 'ResourceNotFoundException':
                logger.info(f"Table '{self.table_name}' does not exist. Creating...")
                self._create_table()
            else:
                raise
    
    def _create_table(self):
        """Create the DynamoDB table"""
        try:
            table = self.dynamodb.create_table(
                TableName=self.table_name,
                KeySchema=[
                    {
                        'AttributeName': 'url',
                        'KeyType': 'HASH'  # Partition key
                    }
                ],
                AttributeDefinitions=[
                    {
                        'AttributeName': 'url',
                        'AttributeType': 'S'  # String
                    },
                    {
                        'AttributeName': 'page_number',
                        'AttributeType': 'N'  # Number
                    }
                ],
                GlobalSecondaryIndexes=[
                    {
                        'IndexName': 'page-number-index',
                        'KeySchema': [
                            {
                                'AttributeName': 'page_number',
                                'KeyType': 'HASH'
                            }
                        ],
                        'Projection': {
                            'ProjectionType': 'ALL'
                        },
                        'ProvisionedThroughput': {
                            'ReadCapacityUnits': 5,
                            'WriteCapacityUnits': 5
                        }
                    }
                ],
                BillingMode='PAY_PER_REQUEST'  # On-demand pricing
            )
            table.wait_until_exists()
            self.table = table
            logger.info(f"Created DynamoDB table '{self.table_name}'")
        except Exception as e:
            logger.error(f"Error creating table: {e}")
            raise
    
    def _post_to_item(self, post: BlogPost) -> dict:
        """Convert BlogPost to DynamoDB item"""
        item = {
            'url': post.url,
            'title': post.title,
            'content': post.content,
            'page_number': post.page_number,
            'date': post.date or '',
            'themes': post.themes,
            'raw_html': post.raw_html or ''
        }
        
        # Convert to DynamoDB-compatible types
        return self._convert_to_dynamodb_types(item)
    
    def _item_to_post(self, item: dict) -> BlogPost:
        """Convert DynamoDB item to BlogPost"""
        # Convert from DynamoDB types
        item = self._convert_from_dynamodb_types(item)
        
        return BlogPost(
            title=item.get('title', ''),
            url=item.get('url', ''),
            content=item.get('content', ''),
            page_number=int(item.get('page_number', 0)),
            date=item.get('date') or None,
            raw_html=item.get('raw_html') or None,
            themes=item.get('themes', [])
        )
    
    def _convert_to_dynamodb_types(self, item: dict) -> dict:
        """Convert Python types to DynamoDB-compatible types"""
        converted = {}
        for key, value in item.items():
            if value is None:
                continue
            elif isinstance(value, (int, float)):
                converted[key] = Decimal(str(value))
            elif isinstance(value, list):
                converted[key] = [self._convert_to_dynamodb_types(v) if isinstance(v, dict) else v for v in value]
            elif isinstance(value, dict):
                converted[key] = self._convert_to_dynamodb_types(value)
            else:
                converted[key] = value
        return converted
    
    def _convert_from_dynamodb_types(self, item: dict) -> dict:
        """Convert DynamoDB types to Python types"""
        converted = {}
        for key, value in item.items():
            if isinstance(value, Decimal):
                converted[key] = int(value) if value % 1 == 0 else float(value)
            elif isinstance(value, list):
                converted[key] = [self._convert_from_dynamodb_types(v) if isinstance(v, dict) else v for v in value]
            elif isinstance(value, dict):
                converted[key] = self._convert_from_dynamodb_types(value)
            else:
                converted[key] = value
        return converted
    
    def save(self, post: BlogPost) -> None:
        """Save a blog post to DynamoDB"""
        try:
            item = self._post_to_item(post)
            self.table.put_item(Item=item)
            logger.debug(f"Saved post to DynamoDB: {post.title}")
        except Exception as e:
            logger.error(f"Error saving post to DynamoDB: {e}")
            raise
    
    def save_all(self, posts: List[BlogPost]) -> None:
        """Save multiple blog posts to DynamoDB using batch write"""
        if not posts:
            logger.warning("No posts to save")
            return
        
        try:
            with self.table.batch_writer() as batch:
                for post in posts:
                    item = self._post_to_item(post)
                    batch.put_item(Item=item)
            logger.info(f"Saved {len(posts)} posts to DynamoDB")
        except Exception as e:
            logger.error(f"Error batch saving posts: {e}")
            raise
    
    def find_by_url(self, url: str) -> Optional[BlogPost]:
        """Find a post by URL"""
        try:
            response = self.table.get_item(Key={'url': url})
            if 'Item' in response:
                return self._item_to_post(response['Item'])
            return None
        except Exception as e:
            logger.error(f"Error finding post by URL: {e}")
            return None
    
    def find_by_page(self, page_number: int) -> List[BlogPost]:
        """Find all posts on a specific page using GSI"""
        try:
            response = self.table.query(
                IndexName='page-number-index',
                KeyConditionExpression='page_number = :page',
                ExpressionAttributeValues={
                    ':page': Decimal(page_number)
                }
            )
            return [self._item_to_post(item) for item in response.get('Items', [])]
        except Exception as e:
            logger.error(f"Error finding posts by page: {e}")
            return []
    
    def find_all(self) -> List[BlogPost]:
        """Get all posts (scan operation - use with caution on large tables)"""
        try:
            posts = []
            response = self.table.scan()
            posts.extend([self._item_to_post(item) for item in response.get('Items', [])])
            
            # Handle pagination if needed
            while 'LastEvaluatedKey' in response:
                response = self.table.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
                posts.extend([self._item_to_post(item) for item in response.get('Items', [])])
            
            return posts
        except Exception as e:
            logger.error(f"Error scanning all posts: {e}")
            return []
    
    def search(self, query: str, limit: int = 10) -> List[BlogPost]:
        """Search posts by semantic similarity - NOT SUPPORTED in DynamoDB alone"""
        # DynamoDB doesn't support vector search natively
        # This would need to be combined with ChromaDB or another vector DB
        logger.warning("Semantic search not supported in DynamoDB. Use ChromaDB for vector search.")
        return []
    
    def exists(self, url: str) -> bool:
        """Check if a post exists"""
        try:
            response = self.table.get_item(Key={'url': url})
            return 'Item' in response
        except Exception as e:
            logger.error(f"Error checking if post exists: {e}")
            return False

