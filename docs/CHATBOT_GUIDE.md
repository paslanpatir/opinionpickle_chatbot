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

All three options use the same published blog content, but they search it in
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
for local installation, secrets, and the app entrypoint. The app owner selects
the provider and model in Streamlit secrets, not through the public interface:

- Gemini: `LLM_PROVIDER = "gemini"` and `GEMINI_API_KEY`. The optional
  `GEMINI_MODEL` defaults to `gemini-3.8-flash`.
- Groq: `LLM_PROVIDER = "groq"` and `GROQ_API_KEY`. The optional `GROQ_MODEL`
  defaults to `openai/gpt-oss-20b`.

If `LLM_PROVIDER` is omitted, Gemini is used. There is no automatic fallback:
missing keys, invalid settings, and provider errors are reported. Model
availability, free-tier eligibility, and prices depend on your account.
Changing this setting affects answers and optional explanations, not the
local embedding model used for search.

For Streamlit Community Cloud, Python 3.12 is a suitable choice for the pinned
CPU PyTorch dependency. If the dependency installer cannot find
`torch==2.7.1+cpu`, check the deployment's Python version. Streamlit documents
that changing an existing app's Python version requires redeployment; save
the app's settings and secrets privately first. See
[Streamlit's Python version instructions](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/upgrade-python).
Cloud installation and available resources should be verified in the actual
deployment.

The separate terminal prototype has different options, including an optional
local-site mode and an excerpt approval prompt. See the
[terminal instructions](../README.md#local-chatbot-prototype); the web app
does not use the terminal's local-site mode.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| A **Bloga sor** result is unrelated | Rephrase the question or use **Yazı bul** to explore approximate suggestions. |
| A new post is missing | Confirm that it is published, in a configured section, and listed in the sitemap; allow up to an hour for the cached posts to refresh. |
| Provider is not configured | Check `LLM_PROVIDER` and the selected provider's API key in Streamlit secrets. Do not share keys. |
| A quota or permission error occurs | Check the selected provider's quota, model access, and billing settings. |
| Semantic features are slow or unavailable | Check the app logs, model download access, dependencies, and available memory; first-time indexing is expensive. |
| The topic count is unavailable | The app cannot reliably count all posts about a topic. Use **Yazı bul** to explore suggestions instead. |
