import importlib.util
import re
import unittest
from unittest.mock import Mock

from local_blog_chat import PublishedPost

if importlib.util.find_spec("sentence_transformers") is not None:
    import numpy as np
    from web_app.semantic_search import build_index, passages, search_excerpts, search_posts, similar_posts


@unittest.skipUnless(importlib.util.find_spec("sentence_transformers"), "Optional semantic model is not installed")
class SemanticSearchTests(unittest.TestCase):
    def tokenizer_model(self):
        model = Mock()
        model.max_seq_length = 62
        model.tokenizer.num_special_tokens_to_add.return_value = 2
        model.tokenizer.side_effect = lambda text, **kwargs: {
            "offset_mapping": [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]
        }
        return model

    def test_passages_cover_the_end_without_redundant_tail(self):
        model = self.tokenizer_model()
        self.assertEqual(passages("bir kısa yazı", model), ["bir kısa yazı"])
        text = " ".join(f"w{i}" for i in range(110))
        chunks = passages(text, model)
        self.assertEqual(len(chunks), 3)
        self.assertIn("w109", chunks[-1])
        self.assertEqual(passages("Aşk,   bir hikâye!", model), ["Aşk,   bir hikâye!"])

    def test_index_search_and_similar_use_all_post_passages(self):
        posts = (
            PublishedPost("Aşk", "https://example.test/1", " ".join(["ilk"] * 60 + ["ayrılık"] * 20)),
            PublishedPost("Sevgi", "https://example.test/2", "sevgi"),
            PublishedPost("Yemek", "https://example.test/3", "yemek"),
        )

        def encode(texts, **kwargs):
            vectors = []
            for text in texts:
                if "ayrılık" in text or text in {"Sevgi", "sevgi", "heartbreak", "Aşk"}:
                    vectors.append([1.0, 0.0])
                else:
                    vectors.append([0.0, 1.0])
            return np.asarray(vectors, dtype=np.float32)

        model = self.tokenizer_model()
        model.encode.side_effect = encode
        index = build_index(posts, model)
        self.assertGreater(sum(index.owners == 0), 1)
        self.assertEqual(set(search_posts("heartbreak", index, model)[:2]), set(posts[:2]))
        self.assertEqual(search_posts("heartbreak", index, model)[-1], posts[2])
        matches = similar_posts(posts[1], index)
        self.assertEqual(matches[0], posts[0])
        self.assertNotIn(posts[1], matches)

    def test_excerpts_include_relevant_passages_from_late_in_the_post(self):
        post = PublishedPost(
            "Bir yazı", "https://example.test/1",
            " ".join(["başlangıç"] * 450 + ["ayrılık"] * 60),
        )
        other = PublishedPost("Yemek", "https://example.test/2", "yemek tarifi")

        def encode(texts, **kwargs):
            return np.asarray(
                [[1.0, 0.0] if "ayrılık" in text or text == "heartbreak" else [0.0, 1.0]
                 for text in texts],
                dtype=np.float32,
            )

        model = self.tokenizer_model()
        model.encode.side_effect = encode
        index = build_index((post, other), model)
        results = search_excerpts("heartbreak", index, model, limit=1)
        self.assertEqual(results[0].url, post.url)
        self.assertIn("ayrılık", results[0].text)
        self.assertGreater(post.text.index("ayrılık"), 4000)
        for excerpt in results[0].text.split("\n...\n"):
            self.assertIn(excerpt, post.text)

    def test_empty_post_and_missing_selection_are_reported(self):
        model = self.tokenizer_model()
        with self.assertRaisesRegex(ValueError, "boş"):
            build_index((PublishedPost("Boş", "https://example.test/1", ""),), model)
        model.encode.return_value = np.asarray([[1.0, 0.0]], dtype=np.float32)
        post = PublishedPost("Bir", "https://example.test/1", "bir metin")
        index = build_index((post,), model)
        with self.assertRaisesRegex(ValueError, "bulunamadı"):
            similar_posts(PublishedPost("İki", "https://example.test/2", "metin"), index)


if __name__ == "__main__":
    unittest.main()
