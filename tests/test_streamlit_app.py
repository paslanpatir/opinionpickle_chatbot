import importlib.util
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from local_blog_chat import PublishedPost
from web_app.blog_summaries import BlogSummary, load_summaries


class BlogSummaryFileTests(unittest.TestCase):
    def test_summary_file_validation(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "summaries.json"
            with self.assertRaisesRegex(ValueError, "bulunamadı"):
                load_summaries(path)
            path.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "JSON"):
                load_summaries(path)
            entry = {"url": "https://example.test/a", "title": "Deniz", "summary": "Deniz yazısı."}
            path.write_text(json.dumps([entry], ensure_ascii=False), encoding="utf-8")
            document, summaries = load_summaries(path)
            self.assertEqual(json.loads(document), [entry])
            self.assertEqual(summaries, [BlogSummary(entry["url"], "Deniz", "Deniz yazısı.", ())])
            for content in ([entry, entry], [{**entry, "keywords": "deniz"}], []):
                with self.subTest(content=content):
                    path.write_text(json.dumps(content), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_summaries(path)

if importlib.util.find_spec("streamlit") is not None:
    import streamlit as st
    from streamlit.testing.v1 import AppTest


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "Optional Streamlit dependency is not installed")
class StreamlitAppTests(unittest.TestCase):
    def setUp(self):
        st.cache_data.clear()
        st.cache_resource.clear()
        self.post = PublishedPost(
            "Deniz", "https://opinionpickle.com/sanrilar/deniz/", "Deniz mavidir."
        )
        self.app_path = str(Path(__file__).resolve().parent.parent / "web_app" / "app.py")

    def click(self, app, label):
        next(button for button in app.button if button.label == label).click().run()

    @unittest.skipUnless(importlib.util.find_spec("sentence_transformers"), "Semantic search is optional")
    @patch("web_app.blog_summaries.load_summaries")
    @patch("web_app.semantic_search.search_excerpts")
    @patch("web_app.semantic_search.build_index")
    @patch("sentence_transformers.SentenceTransformer")
    @patch("infrastructure.adapters.llm.gemini_service.GeminiService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_summary_question_sends_entire_document_and_original_excerpt(
        self, load_posts, chat, model, build_index, search_excerpts, load_summaries_mock
    ):
        load_posts.return_value = [self.post]
        summary = BlogSummary(self.post.url, "Deniz", "Deniz üzerine bir yazı.", ("okyanus",))
        unmatched = [
            BlogSummary(f"https://example.test/{i}", f"Yazı {i}", f"Özet {i}", ())
            for i in range(6)
        ]
        document = json.dumps([
            {"url": item.url, "title": item.title, "summary": item.summary, "keywords": item.keywords}
            for item in [summary, *unmatched]
        ], ensure_ascii=False, indent=2)
        load_summaries_mock.return_value = document, [summary, *unmatched]
        build_index.return_value = "test-index"
        search_excerpts.return_value = [self.post]
        chat.return_value = "Deniz mavidir."
        app = AppTest.from_file(self.app_path)
        app.secrets["GEMINI_API_KEY"] = "test-key"
        app.run()
        app.radio[0].set_value("Özetlerle bloga sor").run()
        self.assertTrue(any("6 özet" in warning.value for warning in app.warning))
        app.text_input[0].set_value("okyanus")
        self.click(app, "Özetlerde ara")
        self.assertFalse(app.exception)
        chat.assert_called_once()
        prompt = chat.call_args.args[0][0]["content"]
        self.assertIn(document, prompt)
        self.assertIn("Özet 5", prompt)
        self.assertIn("Deniz mavidir.", prompt)
        self.assertEqual(app.get("link_button")[0].proto.url, self.post.url)
        build_index.assert_called_once()
        app.run()
        chat.assert_called_once()

    @patch("web_app.blog_summaries.load_summaries")
    @patch("infrastructure.adapters.llm.gemini_service.GeminiService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_missing_summaries_are_reported_without_request(self, load_posts, chat, load_summaries_mock):
        load_posts.return_value = [self.post]
        app = AppTest.from_file(self.app_path).run()
        load_summaries_mock.side_effect = ValueError("Özet dosyası bulunamadı")
        app.radio[0].set_value("Özetlerle bloga sor").run()
        self.assertTrue(any("kullanılamıyor" in element.value for element in app.error))
        chat.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec("sentence_transformers"), "Semantic search is optional")
    @patch("web_app.blog_summaries.load_summaries")
    @patch("web_app.semantic_search.search_excerpts")
    @patch("web_app.semantic_search.build_index")
    @patch("sentence_transformers.SentenceTransformer")
    @patch("infrastructure.adapters.llm.gemini_service.GeminiService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_summary_provider_timeout_shows_error_and_sources(
        self, load_posts, chat, model, build_index, search_excerpts, load_summaries_mock
    ):
        load_posts.return_value = [self.post]
        load_summaries_mock.return_value = (
            '[{"summary": "Deniz özeti."}]', [BlogSummary(self.post.url, "Deniz", "Deniz özeti.", ())]
        )
        build_index.return_value = "test-index"
        search_excerpts.return_value = [self.post]
        chat.side_effect = TimeoutError("The read operation timed out")
        app = AppTest.from_file(self.app_path)
        app.secrets["GEMINI_API_KEY"] = "test-key"
        app.run()
        app.radio[0].set_value("Özetlerle bloga sor").run()
        app.text_input[0].set_value("deniz")
        self.click(app, "Özetlerde ara")
        self.assertFalse(app.exception)
        self.assertTrue(any("başarısız oldu" in element.value for element in app.error))
        self.assertTrue(any("timed out" in element.value for element in app.caption))
        self.assertIn("Deniz özeti.", app.text[0].value)

    @unittest.skipUnless(importlib.util.find_spec("sentence_transformers"), "Semantic search is optional")
    @patch("web_app.semantic_search.search_excerpts")
    @patch("web_app.semantic_search.build_index")
    @patch("sentence_transformers.SentenceTransformer")
    @patch("infrastructure.adapters.llm.gemini_service.urlopen")
    @patch("local_blog_chat.load_published_posts")
    def test_submission_sends_once_and_shows_exact_excerpts(self, load_posts, urlopen, model, build_index, search):
        load_posts.return_value = [self.post]
        build_index.return_value = "test-index"
        search.return_value = [self.post]
        response = {"candidates": [{"content": {"parts": [{"text": "Deniz mavidir."}]}}]}
        urlopen.return_value.__enter__.return_value = BytesIO(json.dumps(response).encode())
        app = AppTest.from_file(self.app_path)
        app.secrets["GEMINI_API_KEY"] = "test-key"
        app.run()
        app.text_input[0].set_value("okyanus")
        self.click(app, "Sor")
        self.assertFalse(app.exception)
        search.assert_called_once()
        self.assertEqual(search.call_args.args[0], "okyanus")
        urlopen.assert_called_once()
        request = urlopen.call_args.args[0]
        self.assertIn("/models/gemini-3.8-flash:generateContent", request.full_url)
        payload = json.loads(request.data)
        self.assertEqual(payload["generationConfig"]["maxOutputTokens"], 8192)
        self.assertEqual(payload["generationConfig"]["thinkingConfig"]["thinkingLevel"], "LOW")
        excerpt = "Başlık: Deniz\nMetin: Deniz mavidir."
        self.assertIn(excerpt, payload["contents"][0]["parts"][0]["text"])
        self.assertEqual(app.text[0].value, excerpt)
        self.assertTrue(any("Seçilen alıntılar" in expander.label for expander in app.expander))
        self.assertTrue(any("Deniz mavidir." in element.value for element in app.markdown))
        app.run()
        urlopen.assert_called_once()

    @unittest.skipUnless(importlib.util.find_spec("sentence_transformers"), "Semantic search is optional")
    @patch("web_app.semantic_search.search_excerpts")
    @patch("web_app.semantic_search.build_index")
    @patch("sentence_transformers.SentenceTransformer")
    @patch("infrastructure.adapters.llm.gemini_service.urlopen")
    @patch("infrastructure.adapters.llm.groq_service.urlopen")
    @patch("local_blog_chat.load_published_posts")
    def test_selected_groq_model_receives_question_without_gemini_fallback(
        self, load_posts, groq_open, gemini_open, model, build_index, search
    ):
        load_posts.return_value = [self.post]
        build_index.return_value = "test-index"
        search.return_value = [self.post]
        response = {"choices": [{"message": {"content": "Deniz mavidir."}}]}
        groq_open.return_value.__enter__.return_value = BytesIO(json.dumps(response).encode())
        app = AppTest.from_file(self.app_path)
        app.secrets["LLM_PROVIDER"] = "groq"
        app.secrets["GROQ_API_KEY"] = "test-key"
        app.secrets["GROQ_MODEL"] = "llama-3.1-8b-instant"
        app.run()
        self.assertTrue(any("Groq" in caption.value for caption in app.caption))
        app.text_input[0].set_value("deniz")
        self.click(app, "Sor")
        self.assertFalse(app.exception)
        groq_open.assert_called_once()
        gemini_open.assert_not_called()
        request = groq_open.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(payload["model"], "llama-3.1-8b-instant")
        self.assertIn("Deniz mavidir.", payload["messages"][0]["content"])
        groq_open.side_effect = URLError("unavailable")
        self.click(app, "Sor")
        self.assertTrue(any("Groq isteği başarısız" in error.value for error in app.error))
        self.assertEqual(groq_open.call_count, 2)
        gemini_open.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec("sentence_transformers"), "Semantic search is optional")
    @patch("web_app.semantic_search.search_excerpts")
    @patch("web_app.semantic_search.build_index")
    @patch("sentence_transformers.SentenceTransformer")
    @patch("infrastructure.adapters.llm.gemini_service.urlopen")
    @patch("local_blog_chat.load_published_posts")
    def test_custom_gemini_model_does_not_force_38_specific_thinking(
        self, load_posts, urlopen, model, build_index, search
    ):
        load_posts.return_value = [self.post]
        build_index.return_value = "test-index"
        search.return_value = [self.post]
        response = {"candidates": [{"content": {"parts": [{"text": "Deniz mavidir."}]}}]}
        urlopen.return_value.__enter__.return_value = BytesIO(json.dumps(response).encode())
        app = AppTest.from_file(self.app_path)
        app.secrets["GEMINI_API_KEY"] = "test-key"
        app.secrets["GEMINI_MODEL"] = "gemini-3.5-flash-lite"
        app.run()
        app.text_input[0].set_value("deniz")
        self.click(app, "Sor")
        self.assertFalse(app.exception)
        request = urlopen.call_args.args[0]
        self.assertIn("/models/gemini-3.5-flash-lite:generateContent", request.full_url)
        self.assertNotIn("thinkingConfig", json.loads(request.data)["generationConfig"])

    @patch("infrastructure.adapters.llm.groq_service.GroqService.chat")
    @patch("infrastructure.adapters.llm.gemini_service.GeminiService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_invalid_configuration_never_falls_back(self, load_posts, gemini_chat, groq_chat):
        load_posts.return_value = [self.post]
        cases = [
            ({"LLM_PROVIDER": "other", "GEMINI_API_KEY": "test-key"}, "LLM_PROVIDER"),
            ({"LLM_PROVIDER": "groq", "GEMINI_API_KEY": "test-key"}, "GROQ_API_KEY"),
            ({"LLM_PROVIDER": "groq", "GROQ_API_KEY": "test-key", "GROQ_MODEL": ""}, "GROQ_MODEL"),
        ]
        for secrets, expected_error in cases:
            with self.subTest(secrets=secrets):
                app = AppTest.from_file(self.app_path)
                for name, value in secrets.items():
                    app.secrets[name] = value
                app.run()
                app.text_input[0].set_value("deniz")
                self.click(app, "Sor")
                self.assertFalse(app.exception)
                self.assertTrue(any(expected_error in error.value for error in app.error))
        gemini_chat.assert_not_called()
        groq_chat.assert_not_called()

    @patch("infrastructure.adapters.llm.gemini_service.GeminiService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_total_count_needs_no_gemini_request(self, load_posts, chat):
        load_posts.return_value = [self.post]
        for question in ("Kaç yazı var?", "Kaç tane yazı var?"):
            with self.subTest(question=question):
                app = AppTest.from_file(self.app_path).run()
                app.text_input[0].set_value(question)
                self.click(app, "Sor")
                self.assertFalse(app.exception)
                self.assertTrue(any("1 yayımlanmış yazı yüklendi" in element.value for element in app.markdown))
        chat.assert_not_called()

    @patch("infrastructure.adapters.llm.gemini_service.GeminiService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_missing_secret_is_reported_without_request(self, load_posts, chat):
        load_posts.return_value = [self.post]
        app = AppTest.from_file(self.app_path).run()
        app.text_input[0].set_value("deniz")
        self.click(app, "Sor")
        self.assertFalse(app.exception)
        self.assertTrue(any("yapılandırılmamış" in element.value for element in app.error))
        chat.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec("sentence_transformers"), "Semantic search is optional")
    @patch("web_app.semantic_search.search_excerpts")
    @patch("web_app.semantic_search.build_index")
    @patch("sentence_transformers.SentenceTransformer")
    @patch("infrastructure.adapters.llm.gemini_service.GeminiService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_provider_error_is_visible_and_excerpts_are_retained(self, load_posts, chat, model, build_index, search):
        load_posts.return_value = [self.post]
        build_index.return_value = "test-index"
        search.return_value = [self.post]
        chat.side_effect = RuntimeError("Gemini quota or rate limit reached.")
        app = AppTest.from_file(self.app_path)
        app.secrets["GEMINI_API_KEY"] = "test-key"
        app.run()
        app.text_input[0].set_value("deniz")
        self.click(app, "Sor")
        self.assertFalse(app.exception)
        self.assertTrue(any("başarısız oldu" in element.value for element in app.error))
        self.assertTrue(any("quota or rate limit" in element.value for element in app.caption))
        self.assertIn("Deniz mavidir.", app.text[0].value)
        chat.assert_called_once()

    @unittest.skipUnless(importlib.util.find_spec("sentence_transformers"), "Semantic search is optional")
    @patch("web_app.semantic_search.search_excerpts")
    @patch("web_app.semantic_search.build_index")
    @patch("sentence_transformers.SentenceTransformer")
    @patch("infrastructure.adapters.llm.gemini_service.urlopen")
    @patch("local_blog_chat.load_published_posts")
    def test_gemini_http_meaning_is_shown_to_visitor(self, load_posts, urlopen, model, build_index, search):
        load_posts.return_value = [self.post]
        build_index.return_value = "test-index"
        search.return_value = [self.post]
        urlopen.side_effect = HTTPError("https://example.test", 503, "unavailable", {}, None)
        app = AppTest.from_file(self.app_path)
        app.secrets["GEMINI_API_KEY"] = "test-key"
        app.run()
        app.text_input[0].set_value("deniz")
        self.click(app, "Sor")
        self.assertFalse(app.exception)
        self.assertTrue(any("HTTP 503" in item.value and "geçici olarak" in item.value for item in app.caption))
        self.assertIn("Deniz mavidir.", app.text[0].value)

    @patch("infrastructure.adapters.llm.gemini_service.GeminiService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_topic_count_does_not_claim_a_total_from_selected_posts(self, load_posts, chat):
        load_posts.return_value = [
            PublishedPost(f"Aşk {i}", f"https://opinionpickle.com/sanrilar/{i}/", "Aşk ve deniz.")
            for i in range(4)
        ]
        questions = (
            "kaç tane yazı aşk ile ilgili?",
            "Deniz hakkında kaç yazı var?",
            "Aşk konulu yazıların sayısı kaçtır?",
            "How many posts are about love?",
        )
        for question in questions:
            with self.subTest(question=question):
                app = AppTest.from_file(self.app_path).run()
                app.text_input[0].set_value(question)
                self.click(app, "Sor")
                self.assertFalse(app.exception)
                self.assertTrue(any("güvenilir biçimde hesaplayamıyorum" in x.value for x in app.markdown))
                self.assertFalse(app.get("link_button"))
        chat.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec("sentence_transformers"), "Semantic search is optional")
    @patch("web_app.semantic_search.build_index")
    @patch("sentence_transformers.SentenceTransformer")
    @patch("infrastructure.adapters.llm.gemini_service.GeminiService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_index_failure_is_reported_without_request(self, load_posts, chat, model, build_index):
        load_posts.return_value = [self.post]
        build_index.side_effect = RuntimeError("Index failed")
        app = AppTest.from_file(self.app_path)
        app.secrets["GEMINI_API_KEY"] = "test-key"
        app.run()
        app.text_input[0].set_value("deniz")
        self.click(app, "Sor")
        self.assertFalse(app.exception)
        self.assertTrue(any("Anlamsal arama kullanılamıyor" in element.value for element in app.error))
        self.assertTrue(any("Index failed" in element.value for element in app.caption))
        chat.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec("sentence_transformers"), "Semantic search is optional")
    @patch("web_app.semantic_search.search_posts")
    @patch("web_app.semantic_search.build_index")
    @patch("sentence_transformers.SentenceTransformer")
    @patch("local_blog_chat.load_published_posts")
    def test_semantic_search_shows_results_without_gemini(self, load_posts, model, build_index, search):
        load_posts.return_value = [self.post]
        build_index.return_value = "test-index"
        search.return_value = [self.post]
        app = AppTest.from_file(self.app_path).run()
        app.radio[0].set_value("Yazı bul").run()
        app.text_input[0].set_value("sea")
        self.click(app, "Ara")
        self.assertFalse(app.exception)
        search.assert_called_once()
        self.assertTrue(any("Önerilen yazılar" in x.value for x in app.subheader))
        self.assertEqual(app.get("link_button")[0].proto.url, self.post.url)

    @unittest.skipUnless(importlib.util.find_spec("sentence_transformers"), "Semantic search is optional")
    @patch("infrastructure.adapters.llm.gemini_service.GeminiService.chat")
    @patch("web_app.semantic_search.similar_posts")
    @patch("web_app.semantic_search.build_index")
    @patch("sentence_transformers.SentenceTransformer")
    @patch("local_blog_chat.load_published_posts")
    def test_similar_recommendations_and_optional_explanation(self, load_posts, model, build_index, similar, chat):
        other = PublishedPost("Göl", "https://opinionpickle.com/sanrilar/gol/", "Göl mavidir.")
        load_posts.return_value = [self.post, other]
        build_index.return_value = "test-index"
        similar.return_value = [other]
        chat.return_value = "İkisi de sudan bahsediyor."
        app = AppTest.from_file(self.app_path)
        app.secrets["GEMINI_API_KEY"] = "test-key"
        app.run()
        app.radio[0].set_value("Benzer yazılar").run()
        self.click(app, "Benzer yazıları bul")
        self.assertFalse(app.exception)
        self.assertEqual(app.get("link_button")[0].proto.url, other.url)
        chat.assert_not_called()
        self.click(app, "Benzerlikleri açıkla")
        self.assertFalse(app.exception)
        chat.assert_called_once()
        self.assertIn("Göl mavidir.", chat.call_args.args[0][0]["content"])
        self.assertTrue(any("sudan bahsediyor" in x.value for x in app.markdown))

    @unittest.skipUnless(importlib.util.find_spec("sentence_transformers"), "Semantic search is optional")
    @patch("infrastructure.adapters.llm.gemini_service.GeminiService.chat")
    @patch("infrastructure.adapters.llm.groq_service.GroqService.chat")
    @patch("web_app.semantic_search.similar_posts")
    @patch("web_app.semantic_search.build_index")
    @patch("sentence_transformers.SentenceTransformer")
    @patch("local_blog_chat.load_published_posts")
    def test_similar_explanation_uses_and_discloses_selected_groq(
        self, load_posts, model, build_index, similar, groq_chat, gemini_chat
    ):
        other = PublishedPost("Göl", "https://opinionpickle.com/sanrilar/gol/", "Göl mavidir.")
        load_posts.return_value = [self.post, other]
        build_index.return_value = "test-index"
        similar.return_value = [other]
        groq_chat.return_value = "Benzerlik açıklaması."
        app = AppTest.from_file(self.app_path)
        app.secrets["LLM_PROVIDER"] = "groq"
        app.secrets["GROQ_API_KEY"] = "test-key"
        app.run()
        app.radio[0].set_value("Benzer yazılar").run()
        self.click(app, "Benzer yazıları bul")
        self.assertTrue(any("Groq" in caption.value for caption in app.caption))
        groq_chat.assert_not_called()
        self.click(app, "Benzerlikleri açıkla")
        self.assertFalse(app.exception)
        groq_chat.assert_called_once()
        gemini_chat.assert_not_called()


if __name__ == "__main__":
    unittest.main()
