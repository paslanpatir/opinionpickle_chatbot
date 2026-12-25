# Data Directory

This directory stores scraped blog posts and processed data.

## Structure

- `raw/` - Raw scraped blog posts (JSON format)
- `processed/` - Processed/cleaned data

## Data Format

Blog posts are stored as JSON files with the following structure:
```json
{
  "title": "Post Title",
  "url": "https://www.opinionpickle.com/post-url",
  "content": "Post content...",
  "page_number": 1,
  "date": "2024-01-01",
  "themes": ["theme1", "theme2"],
  "scraped_at": "2024-01-01T12:00:00"
}
```

