# Notebooks Directory

This directory contains Jupyter notebooks for interactive exploration and testing of the blog chatbot functionality.

## Setup

1. Install Jupyter:
```bash
pip install jupyter ipykernel
```

2. Install the project in development mode:
```bash
pip install -e .
```

3. Start Jupyter:
```bash
jupyter notebook
```

## Notebooks

- `01_scraping_and_storage.ipynb` - Step-by-step guide to scraping and storing blog posts
- `02_querying_posts.ipynb` - Testing query functionality
- `03_theme_analysis.ipynb` - Theme extraction and analysis
- `04_sentiment_analysis.ipynb` - Sentiment analysis examples
- `05_chatbot_interaction.ipynb` - Testing chatbot with different queries

## Usage Tips

- Use `%load_ext autoreload` and `%autoreload 2` to automatically reload code changes
- Import from the project modules: `from domain.entities.blog_post import BlogPost`
- Check the data directory after scraping: `data/raw/` contains JSON files

