# OpinionPickle chatbot guide

This guide describes the optional Streamlit chatbot used with the
Turkish-language OpinionPickle blog. It explains what each option does, how
results are selected, and what the app cannot currently do.

## At a glance

| Option in the app | Purpose | Uses the configured provider? |
| --- | --- | --- |
| **Bloga sor** | Ask a question about selected blog posts. | Yes, for ordinary questions. Recognized count questions do not use the provider. |
| **Yazı bul** | Find posts that may be relevant to a topic or phrase. | No. |
| **Benzer yazılar** | Find posts similar to a selected post. | Only if the visitor clicks **Benzerlikleri açıkla**. |
| **Özetlerle bloga sor** | Ask a question using author-provided summaries and relevant post excerpts. | Yes. |

All four options use the same published blog content, but they search it in
different ways. None provides a guaranteed complete or correct interpretation
of every post.

## Where the posts come from

The web app reads the published site's sitemap and loads the title, text, and
link of posts in these sections:

- `asklar-ve-dertler`
- `ayrilikli-gunler`
- `betimlemeler`
- `dostlarla-bes-cayi`
- `sanrilar`

Only post URLs matching these configured sections and the allowed blog domains
are included. The total shown in the app is the number of posts successfully
loaded from these sections, not necessarily every page on the website. If the
sitemap or a required post cannot be loaded or parsed, the app reports an
error rather than presenting a partial set as complete.

The web app cannot access an author's local Hugo server or unpublished local
changes. Published content is cached for up to one hour, so a newly published
or edited post may not appear immediately.

## 1. Bloga sor: ask about the blog

Choose **Bloga sor**, enter a question, and click **Sor**. Questions can be up
to 1,000 characters.

For an ordinary question, the app:

1. Uses the same semantic index as **Yazı bul** to compare the question with
   titles and passages across the loaded posts.
2. Selects up to five posts and up to three of their most relevant passages
   each. The selected passages come from their original text and can be from
   anywhere in the post.
3. Sends the question, selected titles, and up to 4,000 characters of
   selected passages per post to the configured provider. It asks the provider
   to answer from those excerpts in the user's language.
4. Shows the answer, links to the selected posts, and the excerpts under
   **Seçilen alıntılar**. The excerpts can also be inspected if the request
   fails.

For example, a question about `kalp kırıklığı` can find posts with similar
meaning even if they use different words. Search is approximate and does not
reliably correct every misspelling. There is no minimum similarity cutoff, so
an unrelated question can still receive suggestions. The links are selected
search results, not a guarantee that every post supports the answer.

The provider sees only the selected excerpts, not every post. Its answer can
therefore be incomplete or incorrect. Check the linked posts before relying on an answer.
Each submission is sent as a separate question; earlier questions and answers
are not sent as conversation history.

### Counting posts

- **Kaç tane yazı var?**: Recognized questions about the total number of
  loaded posts are answered directly, without a provider request.
- **Kaç tane yazı aşk ile ilgili?**: Recognized topic-count questions receive
  an explanation that the app cannot reliably calculate that total. The
  selected excerpts are not a count of the whole blog.

The recognition uses patterns rather than full language understanding. Other
wordings may not be recognized, and the provider may still give an inaccurate count.
The app does not currently count all posts on a topic, identify the most common
theme across the blog, or perform a complete sentiment analysis.

## 2. Yazı bul: find posts by meaning

Choose **Yazı bul**, enter a topic or phrase such as `kalp kırıklığı`, and
click **Ara**. The app returns up to five suggested posts.

This option uses the multilingual
`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` model, which
can process Turkish. An embedding is a list of numbers representing text in a
form that can be compared with other text.

When the index is built, the app splits each post into overlapping passages
that fit the model's token limit. It generates embeddings for the passages and
titles. For a search, it compares the query with each title and with the most
similar passage in each post. The ranking combines title similarity (40%),
passage similarity (60%), and a small bonus when a normalized query word
matches a title word.

This approach can suggest related wording even when the words are not exactly
the same, but it does not understand every nuance or reliably correct every
typo. There is no minimum similarity cutoff: even an unrelated query can
return the nearest available posts. Treat results as suggestions, not proof
that a post is about the topic. Search does not send the query or posts to
the configured provider.

## 3. Benzer yazılar: find similar posts

Choose **Benzer yazılar**, select a post, and click **Benzer yazıları bul**.
The app returns up to three other posts; it excludes the selected post.

The app compares the selected post's title embedding with the other titles
and compares an averaged passage embedding for its body with the other posts'
body embeddings. The ranking combines title similarity (25%) and body
similarity (75%). These are approximate comparisons: they do not prove that
the posts have the same theme, sentiment, or meaning. As with search, there
is no minimum similarity cutoff.

### Optional explanation

After recommendations appear, click **Benzerlikleri açıkla** to ask the configured provider to
describe their similarities in Turkish. This sends the titles and the first
1,000 characters of the selected post and each recommendation to that provider.
The explanation is based on those excerpts only and may be inaccurate.
Finding the recommendations does not itself call the provider.

## 4. Özetlerle bloga sor: ask using summaries

The blog owner supplies one UTF-8 JSON file at `data/blog_summaries.json`.
Choose **Özetlerle bloga sor**, enter a question, and click **Özetlerde ara**.
The app sends the entire JSON summary file and the question to the configured
provider. It also uses the local embedding model to select up to five relevant
original post excerpts, which it sends alongside the file. The answer,
selected post links, and sources are shown in the app.

Excerpt search is approximate and can return unrelated results. Summaries can
be incomplete, outdated, or inaccurate, so answers can omit details and cannot
reliably count posts by topic. The feature makes one provider request per
submitted question. Sending the full file on every request increases token
usage and may cause slower responses or exceed the provider's limits; it does
not increase provider quotas.

### Prepare the summaries

Create `data/blog_summaries.json` as a JSON array, for example:

```json
[
  {
    "url": "https://opinionpickle.com/sanrilar/example/",
    "title": "Yazı başlığı",
    "summary": "Yazının ana fikrini ve önemli ayrıntılarını anlatan kısa, doğru bir özet.",
    "keywords": ["tema", "başka bir tema"]
  }
]
```

Replace the example with real posts. Each entry needs a unique `url`, `title`,
and `summary`; `keywords` is an optional array of nonempty strings. Use the
exact published URL from the sitemap, including its trailing slash if present.
All entries are sent, including summaries whose URLs do not match loaded
published posts; unmatched URLs are reported in the app. Suggested links
come from published posts selected by excerpt search. A missing, empty, or
invalid file is reported rather than silently ignored.

For good results, write accurate, distinctive summaries in the post's language,
about two to five sentences each, and add relevant keywords without inventing
details.

**Reminder:** Whenever you publish a new post, add its URL, title, summary,
and optional keywords to `data/blog_summaries.json` in the chatbot repository.
Update its entry when you edit a post. If you also maintain a copy in the blog
repository, keep the chatbot copy in sync. Commit and deploy the updated file
so Streamlit Community Cloud receives it. Local changes are read on the next
app rerun. Do not put sensitive information or API keys in the file.

## Model, caching, and performance

The embedding model runs on the app's CPU, not through the provider. It is downloaded
on first use of a semantic feature and then cached while the app process is
running. The index is cached for up to one hour and rebuilt when needed as
the published post data changes or the cache expires.

The first semantic search or recommendation can take several minutes while
the model loads and all post passages are indexed. Deployment resources may
limit performance or prevent the model from running. An ordinary **Bloga sor**
question also needs this model for retrieval; recognized count questions do
not.

## Privacy and costs

- Do not enter sensitive information in the app.
- For an ordinary **Bloga sor** question, the question and selected excerpts
  are sent to the configured provider automatically; there is no separate
  approval dialog. The app displays which provider is selected.
- **Özetlerle bloga sor** sends the entire author-provided summary file and
  selected excerpts with each submitted question.
- **Yazı bul** and recommendation ranking do not send content to that provider.
  The optional explanation does send the excerpts described above.
- Public visitors use the app owner's selected provider account and quota. The app has no
  built-in global spending or request limit, and free usage is not guaranteed.
  Check the provider's current plan, billing, model limits, and data terms.
  Google states that Gemini free-tier content can be used to improve its products.
- The app does not enable Google Search grounding or upload entire documents.
- Keep API keys in Streamlit secrets, never in the repository or a chat message.

## Setup and deployment

See the [Streamlit setup instructions](../README.md#optional-streamlit-web-app)
for local installation and the app entrypoint.

### Choose the provider and model

The app owner chooses the provider and model for all visitors. Visitors cannot
change them in the chatbot interface. For the deployed app, open **Streamlit
Community Cloud → your app → Settings → Secrets**. For a local web app, use
`.streamlit/secrets.toml` in the project root instead.

Choose **one** of these configurations and replace the key placeholder
privately. Do not copy a real key into this guide, the repository, or a chat.

**Gemini:**

```toml
LLM_PROVIDER = "gemini"
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
GEMINI_MODEL = "gemini-3.8-flash"
```

**Groq:**

```toml
LLM_PROVIDER = "groq"
GROQ_API_KEY = "YOUR_GROQ_API_KEY"
GROQ_MODEL = "openai/gpt-oss-20b"
```

To switch providers, change the single `LLM_PROVIDER` setting to `gemini` or
`groq` and make sure the corresponding API key is present. Both keys can
remain in secrets, but only the selected provider is used. To switch models,
change that provider's model setting to an exact model ID available to your
account. Keep any unrelated secrets you still need.

If `LLM_PROVIDER` is omitted, Gemini is used. The model setting is optional;
the defaults are the models shown above. There is no automatic fallback:
missing keys, invalid settings, and provider errors are reported. Model
availability, free-tier eligibility, and prices depend on your account.
Changing these settings affects answers and optional explanations, not the
local embedding model used for search.

The [`llm_credentials.example.txt`](../config/llm_credentials.example.txt)
file is a template for the older Groq terminal setup. Do not put an API key in
that example file; the Streamlit app does not read it.

### Run the web app locally on Windows

These steps run the Streamlit interface on your computer. The app still reads
the **published** blog over the internet and sends questions to the selected
online provider; it does not read your local Hugo site or run Gemini or Groq
on your computer.

1. Open PowerShell in the project root (the folder containing `README.md`).
   Check that Python 3.12 is available:

   ```powershell
   py -3.12 --version
   ```

   If this fails, install Python 3.12 with the Windows Python launcher and
   reopen PowerShell.

2. Create an isolated environment if you do not already have a suitable
   `.venv` in this project:

   ```powershell
   py -3.12 -m venv .venv
   ```

   The remaining commands use that environment directly; activation is not
   required. If you reuse an existing `.venv`, make sure it uses Python 3.12.

3. Install the web app dependencies:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r web_app\requirements.txt
   ```

   The first installation downloads PyTorch and other packages and may take
   some time. The pinned CPU PyTorch has a Python 3.12 Windows x64 wheel.

4. Create the local secrets folder if necessary, then open its secrets file:

   ```powershell
   New-Item -ItemType Directory -Force -Path .streamlit
   notepad .streamlit\secrets.toml
   ```

   If Notepad asks to create the file, agree. Add **one** of the provider
   configurations from [Choose the provider and model](#choose-the-provider-and-model),
   replace the key placeholder privately, and save. If the file already
   exists, preserve any settings you still need and avoid duplicate keys.
   Cloud secrets are separate and do not automatically appear locally.

   The local secrets file is ignored by Git, but is stored on your computer.
   Never paste its contents into chat or commit it. **Yazı bul**, similar-post
   ranking, and recognized count questions do not require a provider key;
   ordinary questions and optional explanations do.

5. Start the app from the same project root:

   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run web_app\app.py
   ```

   Open the local URL printed in PowerShell, usually
   `http://localhost:8501`, and select an option in the app. The first
   semantic search downloads the embedding model if needed and builds the
   index, so it can take several minutes. Read the terminal output if startup
   fails.

6. To stop the app, press **Ctrl+C** in its PowerShell window. If you change
   local secrets while it is running, stop and start it again. The same
   command in step 5 starts it next time; you do not need to recreate the
   environment or reinstall packages on every run.

For the separate terminal prototype, including its optional local Hugo mode,
see the [terminal instructions](../README.md#local-chatbot-prototype).

### Deploy to Streamlit Community Cloud

For Streamlit Community Cloud, Python 3.12 is a suitable choice for the pinned
CPU PyTorch dependency. If the dependency installer cannot find
`torch==2.7.1+cpu`, check the deployment's Python version. Streamlit documents
that changing an existing app's Python version requires redeployment; save
the app's settings and secrets privately first. See
[Streamlit's Python version instructions](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/upgrade-python).
Cloud installation and available resources should be verified in the actual
deployment.

## Troubleshooting

Gemini errors include a short explanation under **Teknik ayrıntı** and in the
app's server logs. The HTTP code indicates a category, not necessarily the
exact cause:

| Gemini error | Meaning and what to check |
| --- | --- |
| 400 | The request or a model setting is invalid. Check the model and its supported settings. |
| 401 | Authentication failed. Check the API key privately. |
| 403 | Access was denied. Check project permissions and model availability. |
| 404 | The model or API endpoint was not found. Check the model ID. |
| 408 | The request timed out. Try again later. |
| 429 | A quota or rate limit may have been reached. Check the project's limits in AI Studio. |
| 500 | Gemini encountered an internal error. Try again later. |
| 502 | The Gemini service returned an invalid upstream response. Try again later. |
| 503 | The service may be temporarily unavailable or busy. Try again later. |
| 504 | The service did not respond in time. Try again later. |
| Connection error or timeout | The app could not connect or did not receive a response in time. Check connectivity and try again. |

These logs contain the error category and explanation, not the API key,
question, or raw provider error response. For HTTP errors, the app checks up to
16 KiB of the response and reports a recognized status such as `UNAVAILABLE`
when the JSON error code matches the HTTP code. It reports empty, unreadable,
oversized, malformed, or unrecognized responses without logging their contents.
A matching error format or status does not establish whether Google or an
intermediary produced the response. There is no automatic retry or provider
fallback. See [Google's API error reference](https://ai.google.dev/gemini-api/docs/api-errors)
for further details.

| Symptom | What to check |
| --- | --- |
| A **Bloga sor** result is unrelated | Rephrase the question or use **Yazı bul** to explore approximate suggestions. |
| A new post is missing | Confirm that it is published, in a configured section, and listed in the sitemap; allow up to an hour for the cached posts to refresh. |
| Provider is not configured | Check `LLM_PROVIDER` and the selected provider's API key in Streamlit secrets. Do not share keys. |
| A quota or permission error occurs | Check the selected provider's quota, model access, and billing settings. |
| Semantic features are slow or unavailable | Check the app logs, model download access, dependencies, and available memory; first-time indexing is expensive. |
| The topic count is unavailable | The app cannot reliably count all posts about a topic. Use **Yazı bul** to explore suggestions instead. |
