"""Semantic search over published blog posts."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from sentence_transformers import SentenceTransformer

from local_blog_chat import PublishedPost, words

MODEL_ID = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
MODEL_REVISION = "86741b4e3f5cb7765a600d3a3d55a0f6a6cb443d"


@dataclass(frozen=True)
class SearchIndex:
    posts: tuple[PublishedPost, ...]
    titles: NDArray[np.float32]
    passages: NDArray[np.float32]
    passage_texts: tuple[str, ...]
    owners: NDArray[np.int64]
    summaries: NDArray[np.float32]


def passages(text: str, model: SentenceTransformer) -> list[str]:
    offsets = model.tokenizer(
        text, add_special_tokens=False, truncation=False, return_offsets_mapping=True
    )["offset_mapping"]
    if not offsets:
        return []
    size = model.max_seq_length - model.tokenizer.num_special_tokens_to_add(pair=False)
    if size < 2:
        raise ValueError("Modelin izin verdiği metin uzunluğu geçersiz.")
    overlap = min(20, size // 4)
    return [
        text[offsets[start][0]:offsets[min(start + size, len(offsets)) - 1][1]]
        for start in range(0, max(1, len(offsets) - overlap), size - overlap)
    ]


def build_index(posts: tuple[PublishedPost, ...], model: SentenceTransformer) -> SearchIndex:
    if not posts:
        raise ValueError("Aranacak yazı bulunamadı.")
    chunks = []
    owners = []
    for index, post in enumerate(posts):
        for chunk in passages(post.text, model):
            chunks.append(chunk)
            owners.append(index)
    if not chunks or len(set(owners)) != len(posts):
        raise ValueError("Yazılardan biri boş olduğu için arama dizini oluşturulamadı.")
    titles = np.asarray(model.encode([p.title for p in posts], normalize_embeddings=True), dtype=np.float32)
    vectors = np.asarray(model.encode(chunks, normalize_embeddings=True, batch_size=16), dtype=np.float32)
    owners_array = np.asarray(owners, dtype=np.int64)
    summaries = np.vstack([vectors[owners_array == i].mean(axis=0) for i in range(len(posts))])
    norms = np.linalg.norm(summaries, axis=1, keepdims=True)
    if np.any(norms == 0):
        raise ValueError("Arama dizininde geçersiz bir yazı vektörü var.")
    return SearchIndex(posts, titles, vectors, tuple(chunks), owners_array, summaries / norms)


def ranked_posts(
    query: str, index: SearchIndex, model: SentenceTransformer
) -> tuple[list[int], NDArray[np.float32]]:
    query_vector = np.asarray(model.encode([query], normalize_embeddings=True), dtype=np.float32)[0]
    title_scores = index.titles @ query_vector
    chunk_scores = index.passages @ query_vector
    query_words = words(query)
    scores = []
    for i, post in enumerate(index.posts):
        body_score = float(chunk_scores[index.owners == i].max())
        score = 0.4 * float(title_scores[i]) + 0.6 * body_score
        if query_words & words(post.title):
            score += 0.15
        scores.append((score, i))
    scores.sort(key=lambda item: (-item[0], index.posts[item[1]].title))
    return [i for _, i in scores], chunk_scores


def search_posts(query: str, index: SearchIndex, model: SentenceTransformer, limit: int = 5) -> list[PublishedPost]:
    ranked, _ = ranked_posts(query, index, model)
    return [index.posts[i] for i in ranked[:limit]]


def search_excerpts(
    query: str, index: SearchIndex, model: SentenceTransformer, limit: int = 5
) -> list[PublishedPost]:
    ranked, chunk_scores = ranked_posts(query, index, model)
    results = []
    for i in ranked[:limit]:
        chunk_indices = np.flatnonzero(index.owners == i)
        best = sorted(chunk_indices, key=lambda j: (-float(chunk_scores[j]), int(j)))[:3]
        text = "\n...\n".join(index.passage_texts[j] for j in sorted(best))
        post = index.posts[i]
        results.append(PublishedPost(post.title, post.url, text))
    return results


def similar_posts(selected: PublishedPost, index: SearchIndex, limit: int = 3) -> list[PublishedPost]:
    try:
        selected_index = index.posts.index(selected)
    except ValueError as exc:
        raise ValueError("Seçilen yazı arama dizininde bulunamadı.") from exc
    title_scores = index.titles @ index.titles[selected_index]
    body_scores = index.summaries @ index.summaries[selected_index]
    ranked = [
        (0.25 * float(title_scores[i]) + 0.75 * float(body_scores[i]), post)
        for i, post in enumerate(index.posts) if i != selected_index
    ]
    ranked.sort(key=lambda item: (-item[0], item[1].title))
    return [post for _, post in ranked[:limit]]
