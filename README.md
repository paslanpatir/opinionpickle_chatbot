# OpinionPickle Blog Chatbot

An LLM-powered chatbot that answers questions about blog posts from [opinionpickle.com](https://www.opinionpickle.com).

## Features

- **Theme Analysis**: Find posts with specific themes (e.g., "separation theme")
- **Theme Frequency**: Identify most mentioned themes across posts
- **Post Location**: Find which page a specific post is on
- **Sentiment Analysis**: Analyze general sentiment across posts
- **Post Comparison**: Find the most different or similar posts
- **Custom MCP Server**: Utilizes a custom MCP server for enhanced functionality
- **Pydantic Validation**: Type-safe data models with automatic validation
- **Poetry Management**: Modern dependency management with Poetry

## Local chatbot prototype

The separate `local_blog_chat.py` prototype answers questions about published
posts and prints links to its matches. It runs only in your terminal; it does
not add a chatbot to the public website or start a web server. It reads the
live site's sitemap and published post pages each time it starts by default,
rather than using the old scraped database. Its keyword matching is basic, so
rephrase a question if it finds no match.

Ask "how many posts do we have" or "how many posts are there" to count the
loaded posts without an API request. This is a total for the selected source
and configured sections, not a count of posts about a particular topic.

To read the site running at `http://localhost:1313` instead, start that site
first and add `--local-site`, for example:

```powershell
python local_blog_chat.py --enable-groq --confirm-free-tier --local-site
```

The local sitemap may include unpublished drafts. Questions and matching
excerpts, including drafts, are sent to the selected AI provider. Only use
this option for content you are comfortable sharing; do not enter sensitive
information. The local server must remain running. Without `--local-site`, the
prototype continues to use the published site.

Add `--preview-excerpts` to display the exact selected titles and excerpts and
approve each API request before it is sent. Enter `y` or `yes` to send the
question and excerpts; any other response cancels that request. This option
works with either provider and either site.

### Groq

Groq is disabled by default. Before enabling it, check your organization's
[plan and billing](https://console.groq.com/settings/billing/plans) and
[model limits](https://console.groq.com/settings/limits). The script cannot
verify that usage is free or prevent charges on a paid plan. Questions and
selected published post excerpts are sent to Groq; do not enter sensitive
information.

With Python 3.10 or later, copy the example credentials file:

```powershell
Copy-Item config\llm_credentials.example.txt config\llm_credentials.txt
```

Open `config\llm_credentials.txt` locally and replace `YOUR_GROQ_API_KEY` with
your key. Keep the first line as `groq`; the third line selects the model. The
file is ignored by Git, but is stored as plaintext on your computer. Do not
paste the key into chat or commit the file. Then run:

```powershell
python local_blog_chat.py --enable-groq --confirm-free-tier
```

The default model is `openai/gpt-oss-20b`; use `--model MODEL_ID` to select
another model after checking its eligibility. Alternatively, set `GROQ_API_KEY`
and optionally `GROQ_MODEL` as environment variables; an environment API key
takes precedence over the credentials file. `--model` overrides either model.
Both flags are required: they
enable API calls and confirm that you checked billing, but do not enforce it.
The default limit is five requests per process; `--max-requests 3` changes it.
The limit resets on restart and does not track other usage. Rate-limit errors
are shown without a paid fallback. Type `quit` to exit. If you used an
environment variable, clear it from the PowerShell session with:

```powershell
Remove-Item Env:\GROQ_API_KEY
```

For an HTTP 403 error, check the selected model's
[organization](https://console.groq.com/settings/limits) and
[project](https://console.groq.com/settings/project/limits) permissions and
your Groq logs. A free-plan listing does not guarantee that the model is
enabled for your project.

### Gemini

**Gemini is disabled by default.** Do not enable it unless you have checked
that your Google project has no paid billing enabled and that your chosen model
is available on its free tier. The script cannot verify your billing status or
guarantee zero charges. The per-session request limit is only an extra guard;
it resets when the process restarts and does not measure other API usage.
Provider terms and free-tier limits can change:
[pricing](https://ai.google.dev/gemini-api/docs/pricing) and
[rate limits](https://ai.google.dev/gemini-api/docs/rate-limits).
Requests and selected excerpts are sent to Google, which states that free-tier
content may be used to improve its products. Do not enter sensitive information.

To try it, use a Python 3.10 or later interpreter and PowerShell from this
project's root. The prototype uses only Python's standard library. First create
an API key for your verified free-tier project in Google AI Studio. Keep the
key private and do not add it to Git or share it in chat. Enter it only in your
own terminal:

```powershell
$secureKey = Read-Host "Gemini API key" -AsSecureString
$env:GEMINI_API_KEY = [System.Net.NetworkCredential]::new("", $secureKey).Password
Remove-Variable secureKey
```

In the following command, replace `YOUR-FREE-TIER-MODEL` with the exact model ID
that Google AI Studio shows as available for your project:

```powershell
python local_blog_chat.py --enable-gemini --confirm-free-tier --model YOUR-FREE-TIER-MODEL
```

The two flags are an explicit opt-in and your confirmation that you checked
billing; they do not enforce Google's billing settings. The default maximum is
five Gemini requests per process; `--max-requests 3` changes that session limit.
A quota error is shown to you; no paid fallback is attempted. Type `quit` to
exit and clear the key from the current PowerShell session with:

```powershell
Remove-Item Env:\GEMINI_API_KEY
```

The prototype requires access to the selected site's sitemap and articles. It
selects post URLs in the configured sections. The live-site mode does not read
local unpublished changes. Review the answers and linked sources: AI responses
can still be inaccurate.

## Optional Streamlit web app

For a feature-by-feature explanation, see the
[chatbot guide](docs/CHATBOT_GUIDE.md).

The separate web app reads **only the published blog**; it cannot read your
computer's `localhost:1313`. Its interface offers three options:

- **Bloga sor** uses semantic search to select up to five posts and relevant
  passages, then sends them with the question to the configured provider.
  "Kaç yazı var?" returns the loaded total without an API request.
  Recognized topic-count questions explain that a blog-wide count cannot be
  determined from the selected excerpts; other phrasings may still produce
  inaccurate answers.
- **Yazı bul** uses a multilingual model to suggest posts by meaning.
- **Benzer yazılar** recommends posts by title and content similarity. An
  optional explanation sends the first 1,000 characters of the selected
  post and each recommendation to the configured provider.

Semantic results are approximate, not verified claims about themes or tone.
The **Özetlerle bloga sor** option sends the entire author-provided summary file
and selected post excerpts to the selected provider. See the
[chatbot guide](docs/CHATBOT_GUIDE.md#4-özetlerle-bloga-sor-ask-using-summaries)
for the required JSON file and its format.
The free embedding model runs inside the app; it downloads on first use and
builds an index of all published post passages, so initial use can take time
and memory. Streamlit Community Cloud's available resources may limit it. The
model and index are cached, and the index refreshes with the published posts.
Search and recommendations themselves do not send content to an AI provider.

To try it locally with Python 3.10 or later:

1. Install the optional dependency:
   ```powershell
   python -m pip install -r web_app\requirements.txt
   ```
   Use the same Python environment selected in VS Code if you want editor
   diagnostics and the terminal to use the same dependencies.
2. Create `.streamlit\secrets.toml` in the project root and configure one
   provider privately. For Gemini:
   ```toml
   LLM_PROVIDER = "gemini"
   GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
   GEMINI_MODEL = "gemini-3.8-flash"
   ```
   Alternatively, for Groq:
   ```toml
   LLM_PROVIDER = "groq"
   GROQ_API_KEY = "YOUR_GROQ_API_KEY"
   GROQ_MODEL = "openai/gpt-oss-20b"
   ```
   Replace the placeholder with your own key. The provider defaults to Gemini
   if `LLM_PROVIDER` is omitted; the model defaults to the model shown for the
   selected provider if its model setting is omitted. You can set another
   model ID available to your account. The same provider and model are used for
   questions and optional explanations; there is no automatic provider
   fallback. Visitors cannot change these settings.

   Secret files are ignored by Git; do not commit them or share keys in chat.
3. Run:
   ```powershell
   python -m streamlit run web_app\app.py
   ```

For Streamlit Community Cloud, select `app.py` inside the `web_app` folder as
the entrypoint and add the same settings in the app's
[Secrets settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management).
When creating a deployment, Python 3.12 is a suitable choice for the CPU
PyTorch dependency. Cloud installation and resource availability have not
been verified. The app's own requirements file keeps Streamlit optional for
the terminal app.

**Public usage:** Visitors use the selected provider's account and can exhaust
its quota. The web app has no built-in rate or spending limit. Check the
provider's plan, billing, model availability, and data terms before making it
public; the app cannot guarantee free usage. Questions and selected excerpts
are sent to the configured provider. Google states that Gemini free-tier
content can be used to improve its products. The app does not enable Google
Search grounding.

## Setup

### Using Poetry (Recommended)

1. Install Poetry if you haven't already:
```bash
# On Windows (PowerShell)
(Invoke-WebRequest -Uri https://install.python-poetry.org -UseBasicParsing).Content | python -

# On macOS/Linux
curl -sSL https://install.python-poetry.org | python3 -
```

2. Install dependencies:
```bash
poetry install
```

3. Activate the virtual environment:
```bash
poetry shell
```

4. Set up environment variables:
Create a `.env` file in the project root:
```env
# Required: Choose one LLM provider
OPENAI_API_KEY=your_openai_api_key_here
# OR
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Optional: Configuration
BLOG_URL=https://www.opinionpickle.com
LLM_MODEL=gpt-4
LLM_PROVIDER=openai
EMBEDDING_MODEL=all-MiniLM-L6-v2
CHROMA_PERSIST_DIR=./chroma_db

# Optional: MCP Server (if using custom MCP server)
MCP_SERVER_PATH=path_to_your_mcp_server
MCP_SERVER_ARGS=

# Optional: Prompt Management
PROMPTS_DIR=prompts/templates

# Optional: DynamoDB (for hybrid storage)
DYNAMODB_TABLE_NAME=blog-posts
DYNAMODB_REGION=us-east-1
# DYNAMODB_ENDPOINT_URL=http://localhost:8000  # For local DynamoDB
```

5. Run the chatbot:
```bash
poetry run python main.py
# Or if in poetry shell:
python main.py
```

### Using pip (Alternative)

1. Create and activate virtual environment:
```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Follow steps 4-5 from Poetry setup above.

## Project Structure

This project follows **Domain-Driven Design (DDD)** with **Hexagonal Architecture** (Ports and Adapters):

```
opionpickle/
├── domain/                      # Domain layer - Core business logic
│   ├── entities/                # Domain entities (Pydantic models)
│   │   └── blog_post.py         # BlogPost entity
│   ├── value_objects/           # Value objects (Pydantic models)
│   │   ├── theme.py             # Theme value object
│   │   └── sentiment.py         # Sentiment value object
│   └── services/                # Domain services
│       └── theme_extractor.py   # Theme extraction logic
│
├── application/                 # Application layer - Use cases and services
│   ├── use_cases/               # Application use cases
│   │   ├── fetch_posts_use_case.py
│   │   └── query_posts_use_case.py
│   └── services/                # Application services
│       ├── theme_service.py
│       ├── sentiment_service.py
│       ├── post_comparison_service.py
│       └── chatbot_service.py
│
├── ports/                       # Ports - Interfaces (contracts)
│   ├── repositories/            # Repository interfaces
│   │   └── blog_post_repository.py
│   ├── llm/                     # LLM service interfaces
│   │   └── llm_service_port.py
│   ├── scrapers/                # Scraper interfaces
│   │   └── blog_scraper_port.py
│   ├── mcp/                     # MCP client interfaces
│   │   └── mcp_client_port.py
│   └── prompts/                 # Prompt manager interfaces
│       └── prompt_manager_port.py
│
├── infrastructure/              # Infrastructure layer - Adapters
│   ├── adapters/               # Adapter implementations
│   │   ├── database/
│   │   │   ├── chromadb_repository.py
│   │   │   ├── dynamodb_repository.py
│   │   │   └── hybrid_repository.py
│   │   ├── llm/
│   │   │   ├── openai_service.py
│   │   │   └── anthropic_service.py
│   │   ├── scrapers/
│   │   │   ├── beautifulsoup_scraper.py
│   │   │   └── data_storage.py
│   │   ├── mcp/
│   │   │   └── mcp_client_adapter.py
│   │   └── prompts/
│   │       └── json_prompt_manager.py
│   └── config/
│       └── config.py            # Pydantic-based configuration
│
├── prompts/                     # Prompt templates
│   └── templates/
│       ├── system_prompts.json
│       └── query_handlers.json
│
├── data/                        # Data storage
│   ├── raw/                     # Raw scraped posts (JSON)
│   └── processed/               # Processed data
│
├── scripts/                     # Utility scripts
│   ├── verify_setup.py          # Environment verification
│   ├── scrape_all_pages.py      # Scrape all blog pages
│   ├── extract_themes.py        # Extract themes from posts
│   ├── save_to_databases.py     # Save posts to DynamoDB/ChromaDB
│   ├── test_scraping.py         # Test scraping functionality
│   └── ...                      # Other utility scripts
│
├── notebooks/                   # Jupyter notebooks for exploration
│   ├── 00_setup_verification.ipynb
│   ├── 01_scraping_and_storage.ipynb
│   └── 02_pydantic_validation.ipynb
│
├── docs/                        # Documentation
│   ├── HYBRID_STORAGE_GUIDE.md  # DynamoDB + ChromaDB guide
│   ├── DYNAMODB_SETUP.md        # DynamoDB setup instructions
│   └── POETRY_SETUP.md          # Poetry setup guide
│
├── pyproject.toml               # Poetry configuration
├── main.py                      # Main entry point
└── README.md                    # This file
```

### Architecture Principles

- **Domain Layer**: Contains core business logic, entities, and value objects. No dependencies on external frameworks.
- **Application Layer**: Contains use cases and application services that orchestrate domain logic.
- **Ports**: Define interfaces/contracts that the application depends on.
- **Infrastructure Layer**: Implements the ports with concrete adapters (database, LLM APIs, web scrapers, etc.).
- **Pydantic Models**: All domain entities and value objects use Pydantic for validation and serialization.
- **Poetry**: Modern dependency management with lock file for reproducible builds.

## Usage Examples

- "Show me posts where separation theme is strong"
- "Show me which themes are mentioned the most"
- "X post is in which page"
- "What is the general sentiment in the posts"
- "Which post is the most different"

## Prompt Management

Prompts are managed externally in JSON files, allowing you to modify them without changing code. See `prompts/README.md` for details.

- **Location**: `prompts/templates/` (configurable via `PROMPTS_DIR`)
- **Files**:
  - `system_prompts.json` - Contains system prompts and templates for different query types
  - `query_handlers.json` - Maps query patterns to prompt types

You can:
- Modify existing prompts by editing JSON files
- Add new prompt types for different use cases
- Customize prompt templates for specific query patterns
- Hot-reload prompts without restarting the application

## Data Storage

### Local Storage

Scraped blog posts are automatically saved to the `data/` directory:
- `data/raw/` - Raw scraped posts in JSON format (one file per post or batch files)
- `data/processed/` - Processed/cleaned data (if needed)

Posts are stored with metadata including title, URL, content, page number, date, themes, and scrape timestamp.

### Database Storage (Hybrid)

The project uses a **hybrid storage approach**:
- **DynamoDB**: Fast structured queries (by URL, by page)
- **ChromaDB**: Semantic/vector search for finding similar posts

To save posts to both databases:
```bash
python scripts/save_to_databases.py
```

See `docs/HYBRID_STORAGE_GUIDE.md` for detailed setup and usage instructions.

## Scripts

Utility scripts are available in the `scripts/` directory:

- `verify_setup.py` - Verify environment and dependencies
- `scrape_all_pages.py` - Scrape all blog pages
- `extract_themes.py` - Extract themes from scraped posts
- `save_to_databases.py` - Save posts to DynamoDB and ChromaDB
- `test_scraping.py` - Test scraping functionality

Run scripts from the project root:
```bash
python scripts/script_name.py
```

## Notebooks

Interactive Jupyter notebooks are available in the `notebooks/` directory for step-by-step exploration:

- `00_setup_verification.ipynb` - Verify setup and dependencies
- `01_scraping_and_storage.ipynb` - Learn how to scrape and store posts
- `02_pydantic_validation.ipynb` - Test Pydantic models

To use notebooks:
```bash
poetry add --group dev jupyter ipykernel
poetry run jupyter notebook
```

## Development

### Adding Dependencies

```bash
# Add a production dependency
poetry add package-name

# Add a development dependency
poetry add --group dev package-name
```

### Running Tests

```bash
poetry run pytest
```

### Code Formatting

```bash
poetry run black .
poetry run ruff check .
```

## Pydantic Benefits

- **Automatic Validation**: All data is validated when models are created
- **Type Safety**: Full type hints and IDE support
- **Serialization**: Easy JSON serialization/deserialization with `model_dump()` and `model_validate()`
- **Documentation**: Field descriptions and validation rules
- **Error Messages**: Clear validation error messages

## Version 2

Future plans include binding this chatbot directly to the blog website.
