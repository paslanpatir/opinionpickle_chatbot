# Next Steps Guide

Follow these steps to get your chatbot up and running!

## ✅ What You've Already Done

- ✅ Project structure is set up (DDD with Ports & Adapters)
- ✅ Scripts are organized in `scripts/` folder
- ✅ Documentation is in `docs/` folder
- ✅ Posts are scraped (97+ posts in `data/raw/`)

## 🎯 Step-by-Step Workflow

### Step 1: Verify Your Setup

First, make sure everything is configured correctly:

```bash
python scripts/verify_setup.py
```

This will check:
- Python version
- Dependencies
- Environment variables
- Project structure

**What to fix if needed:**
- Install missing dependencies: `pip install -r requirements.txt`
- Create `.env` file with your API keys (see below)

---

### Step 2: Configure Environment Variables

Create a `.env` file in the project root (if you haven't already):

```env
# Required: Choose ONE LLM provider
OPENAI_API_KEY=your_openai_api_key_here
# OR
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Optional: LLM Configuration
LLM_MODEL=gpt-4
LLM_PROVIDER=openai

# Optional: DynamoDB (if you want to use it)
# If not configured, it will use ChromaDB only
DYNAMODB_TABLE_NAME=blog-posts
DYNAMODB_REGION=us-east-1
```

**Note:** If you don't have DynamoDB set up, that's fine! The system will automatically use ChromaDB only.

---

### Step 3: Extract Themes from Posts (Optional but Recommended)

Your posts are scraped, but themes might not be extracted yet:

```bash
python scripts/extract_themes.py
```

This will:
- Load all posts from `data/raw/`
- Extract themes using the `ThemeExtractor`
- Update posts with theme information
- Save updated posts back to `data/raw/`

---

### Step 4: Save Posts to Databases

Save your scraped posts to the databases (ChromaDB and optionally DynamoDB):

```bash
python scripts/save_to_databases.py
```

This will:
- Load posts from `data/raw/`
- Save to ChromaDB (for semantic search)
- Save to DynamoDB (if configured, for fast queries)
- Verify the save operation

**Expected output:**
```
[OK] Loaded 97 posts
[OK] Saved 97 posts to both repositories
[OK] ChromaDB: Found 3 posts matching 'ayrılık'
[OK] Total posts in database: 97
```

---

### Step 5: Test the Chatbot

Now you're ready to run the chatbot!

```bash
python main.py
```

The chatbot will:
1. Initialize repositories (DynamoDB + ChromaDB or ChromaDB only)
2. Load posts (from database or scrape if needed)
3. Start an interactive chat session

**Try asking:**
- "Show me posts where separation theme is strong"
- "Which themes are mentioned the most?"
- "What is the general sentiment in the posts?"
- "Which post is the most different?"

---

## 🔄 Alternative: Start Fresh

If you want to scrape everything fresh:

```bash
# 1. Scrape all pages
python scripts/scrape_all_pages.py

# 2. Extract themes
python scripts/extract_themes.py

# 3. Save to databases
python scripts/save_to_databases.py

# 4. Run chatbot
python main.py
```

---

## 🐛 Troubleshooting

### "No module named 'X'"
```bash
pip install -r requirements.txt
```

### "OPENAI_API_KEY is required"
- Check your `.env` file exists
- Make sure the API key is set correctly
- Restart your terminal/IDE after creating `.env`

### "Could not initialize DynamoDB"
- This is **OK**! The system will use ChromaDB only
- If you want DynamoDB, configure AWS credentials:
  ```bash
  aws configure
  # or set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY
  ```

### "No posts found"
- Make sure posts are in `data/raw/`
- Run `python scripts/scrape_all_pages.py` first

---

## 📚 What's Next?

Once the chatbot is working:

1. **Customize Prompts**: Edit `prompts/templates/system_prompts.json`
2. **Add More Themes**: Update `domain/services/theme_extractor.py`
3. **Test Different Queries**: Try various questions in the chatbot
4. **Explore Notebooks**: Use Jupyter notebooks for deeper analysis

---

## 🎓 Learning Path

If you want to understand the code step-by-step:

1. **Start with notebooks:**
   - `notebooks/00_setup_verification.ipynb` - Verify setup
   - `notebooks/01_scraping_and_storage.ipynb` - Learn scraping
   - `notebooks/02_pydantic_validation.ipynb` - Understand models

2. **Read the code:**
   - `domain/entities/blog_post.py` - Core data model
   - `application/services/chatbot_service.py` - Chatbot logic
   - `infrastructure/adapters/` - How things connect

3. **Run scripts individually:**
   - Each script in `scripts/` does one thing
   - Run them one by one to see what happens

---

## 💡 Quick Start (TL;DR)

```bash
# 1. Verify setup
python scripts/verify_setup.py

# 2. Extract themes (if not done)
python scripts/extract_themes.py

# 3. Save to databases
python scripts/save_to_databases.py

# 4. Run chatbot
python main.py
```

That's it! 🎉

