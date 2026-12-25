"""
Main entry point for OpinionPickle Blog Chatbot
"""
import sys
import logging
from typing import Union
from sentence_transformers import SentenceTransformer

# Infrastructure
from infrastructure.config.config import Config
from infrastructure.adapters.database.chromadb_repository import ChromaDBRepository
from infrastructure.adapters.database.dynamodb_repository import DynamoDBRepository
from infrastructure.adapters.database.hybrid_repository import HybridRepository
from infrastructure.adapters.scrapers.beautifulsoup_scraper import BeautifulSoupScraper
from infrastructure.adapters.scrapers.data_storage import DataStorage
from infrastructure.adapters.llm.openai_service import OpenAIService
from infrastructure.adapters.llm.anthropic_service import AnthropicService
from infrastructure.adapters.mcp.mcp_client_adapter import MCPClientAdapter
from infrastructure.adapters.prompts.json_prompt_manager import JSONPromptManager

# Domain
from domain.services.theme_extractor import ThemeExtractor

# Application
from application.use_cases.fetch_posts_use_case import FetchPostsUseCase
from application.use_cases.query_posts_use_case import QueryPostsUseCase
from application.services.theme_service import ThemeService
from application.services.sentiment_service import SentimentService
from application.services.post_comparison_service import PostComparisonService
from application.services.chatbot_service import ChatbotService

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_llm_service(provider: str, model: str) -> Union[OpenAIService, AnthropicService]:
    """Factory method to create LLM service"""
    if provider == "openai":
        return OpenAIService(model=model)
    elif provider == "anthropic":
        return AnthropicService(model=model)
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")


def main():
    """Main function"""
    # Validate configuration
    try:
        Config.validate()
    except ValueError as e:
        logger.error(str(e))
        sys.exit(1)
    
    # Get configuration
    blog_url = Config.BLOG_URL
    model = Config.LLM_MODEL
    provider = Config.LLM_PROVIDER
    force_refresh = "--refresh" in sys.argv
    
    logger.info("Initializing OpinionPickle Blog Chatbot...")
    
    # Initialize infrastructure adapters
    # Use hybrid repository (DynamoDB + ChromaDB)
    dynamodb_repo = None
    try:
        # Initialize DynamoDB repository
        dynamodb_repo = DynamoDBRepository(
            table_name=Config.DYNAMODB_TABLE_NAME,
            region_name=Config.DYNAMODB_REGION,
            endpoint_url=Config.DYNAMODB_ENDPOINT_URL
        )
        logger.info("DynamoDB repository initialized")
    except Exception as e:
        logger.warning(f"Could not initialize DynamoDB: {e}")
        logger.info("Falling back to ChromaDB only")
        dynamodb_repo = None
    
    # Initialize ChromaDB repository
    chromadb_repo = ChromaDBRepository(
        persist_directory=Config.CHROMA_PERSIST_DIR,
        embedding_model=Config.EMBEDDING_MODEL
    )
    logger.info("ChromaDB repository initialized")
    
    # Use hybrid repository if DynamoDB is available, otherwise just ChromaDB
    if dynamodb_repo:
        repository = HybridRepository(dynamodb_repo, chromadb_repo)
        logger.info("Using hybrid repository (DynamoDB + ChromaDB)")
    else:
        repository = chromadb_repo
        logger.info("Using ChromaDB repository only")
    
    scraper = BeautifulSoupScraper(base_url=blog_url)
    
    # Initialize data storage
    data_storage = DataStorage(data_dir="data/raw")
    
    # Initialize domain services
    theme_extractor = ThemeExtractor()
    
    # Initialize application use cases
    fetch_use_case = FetchPostsUseCase(
        scraper=scraper,
        repository=repository,
        theme_extractor=theme_extractor,
        data_storage=data_storage
    )
    
    query_use_case = QueryPostsUseCase(repository=repository)
    
    # Fetch and process posts
    try:
        post_count = fetch_use_case.execute(
            force_refresh=force_refresh,
            max_pages=Config.MAX_PAGES
        )
        logger.info(f"Loaded {post_count} posts")
    except Exception as e:
        logger.error(f"Error fetching posts: {e}")
        sys.exit(1)
    
    # Initialize application services
    theme_service = ThemeService(
        repository=repository,
        theme_extractor=theme_extractor
    )
    
    sentiment_service = SentimentService(repository=repository)
    
    embedding_model = SentenceTransformer(Config.EMBEDDING_MODEL)
    post_comparison_service = PostComparisonService(
        repository=repository,
        embedding_model=embedding_model
    )
    
    # Initialize LLM service
    try:
        llm_service = create_llm_service(provider, model)
    except Exception as e:
        logger.error(f"Error initializing LLM service: {e}")
        sys.exit(1)
    
    # Initialize prompt manager
    prompt_manager = JSONPromptManager(prompts_dir=Config.PROMPTS_DIR)
    logger.info(f"Prompt manager initialized (prompts from: {Config.PROMPTS_DIR})")
    
    # Initialize MCP client (optional)
    mcp_client = None
    if Config.MCP_SERVER_PATH:
        mcp_client = MCPClientAdapter(
            server_path=Config.MCP_SERVER_PATH,
            server_args=Config.MCP_SERVER_ARGS
        )
        if mcp_client.is_configured():
            mcp_client.start_server()
            logger.info("MCP server connected")
        else:
            logger.warning("MCP server path configured but not found")
    
    # Initialize chatbot service
    try:
        chatbot_service = ChatbotService(
            llm_service=llm_service,
            prompt_manager=prompt_manager,
            theme_service=theme_service,
            sentiment_service=sentiment_service,
            post_comparison_service=post_comparison_service,
            query_use_case=query_use_case
        )
        
        logger.info("Chatbot ready!")
        
        # Start interactive chat
        chatbot_service.chat()
        
    except Exception as e:
        logger.error(f"Error initializing chatbot: {e}")
        sys.exit(1)
    finally:
        # Cleanup
        if mcp_client:
            mcp_client.stop_server()


if __name__ == "__main__":
    main()
