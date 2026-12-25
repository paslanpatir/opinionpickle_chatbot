# Prompt Management

This directory contains prompt templates that are used by the chatbot. Prompts are managed externally from the code, allowing you to modify them without changing the application code.

## Structure

- `templates/system_prompts.json` - Contains system prompts and user prompt templates for different query types
- `templates/query_handlers.json` - Maps query patterns to prompt types

## Adding New Prompts

### 1. Add a new prompt type in `system_prompts.json`:

```json
{
  "your_custom_type": {
    "system": "Your system prompt here",
    "user_template": "Your user prompt template with {context} and {query} placeholders"
  }
}
```

### 2. Add query handler in `query_handlers.json`:

```json
{
  "your_query_handler": {
    "patterns": ["pattern1", "pattern2"],
    "prompt_type": "your_custom_type"
  }
}
```

## Prompt Types

- `default` - General purpose queries
- `theme_analysis` - Theme-related queries
- `sentiment_analysis` - Sentiment-related queries
- `post_search` - Search and location queries
- `comparison` - Comparison queries

## Template Variables

- `{context}` - Will be replaced with relevant blog post context
- `{query}` - Will be replaced with the user's query

## Hot Reloading

The prompt manager supports hot reloading. You can call `prompt_manager.reload_prompts()` to reload prompts from files without restarting the application.

## Example

To add a new prompt for "summary" queries:

1. Add to `system_prompts.json`:
```json
{
  "summary": {
    "system": "You are an expert at summarizing blog posts concisely.",
    "user_template": "Summarize the following blog posts:\n{context}\n\nUser question: {query}"
  }
}
```

2. Add to `query_handlers.json`:
```json
{
  "summary_queries": {
    "patterns": ["summarize", "summary", "brief"],
    "prompt_type": "summary"
  }
}
```

The system will automatically detect queries containing these patterns and use the "summary" prompt type.

