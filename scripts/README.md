# Scripts Directory

This directory contains utility scripts for the OpinionPickle Blog Chatbot project.

## Available Scripts

### Setup and Verification

- **`verify_setup.py`** - Verifies your environment setup, dependencies, and configuration
  ```bash
  python scripts/verify_setup.py
  ```

### Web Scraping

- **`scrape_all_pages.py`** - Scrapes all pages from the blog and saves posts to `data/raw/`
  ```bash
  python scripts/scrape_all_pages.py
  ```

- **`test_scraping.py`** - Tests the web scraping functionality
  ```bash
  python scripts/test_scraping.py
  ```

- **`inspect_blog_html.py`** - Inspects the blog's HTML structure (useful for debugging)

### Data Processing

- **`extract_themes.py`** - Extracts themes from scraped posts and updates them
  ```bash
  python scripts/extract_themes.py
  ```

### Database Operations

- **`save_to_databases.py`** - Saves scraped posts to both DynamoDB and ChromaDB
  ```bash
  python scripts/save_to_databases.py
  ```

- **`test_hybrid_storage.py`** - Tests the hybrid storage (DynamoDB + ChromaDB) functionality

## Usage

All scripts should be run from the project root directory:

```bash
# From project root
python scripts/script_name.py
```

## Requirements

Make sure you have:
1. Installed all dependencies (`pip install -r requirements.txt` or `poetry install`)
2. Set up your `.env` file with required configuration
3. (For database scripts) Configured AWS credentials for DynamoDB (if using)

## Notes

- Scripts automatically handle Windows console encoding issues
- Scripts add the project root to `sys.path` automatically
- Check individual script files for specific requirements and usage

