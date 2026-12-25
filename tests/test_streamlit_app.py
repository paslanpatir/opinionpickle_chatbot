import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

from local_blog_chat import PublishedPost

if importlib.util.find_spec("streamlit") is not None:
    import streamlit as st
    from streamlit.testing.v1 import AppTest


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "Optional Streamlit dependency is not installed")
class StreamlitAppTests(unittest.TestCase):
    def setUp(self):
        st.cache_data.clear()
        self.post = PublishedPost(
            "Deniz", "https://opinionpickle.com/sanrilar/deniz/", "Deniz mavidir."
        )
        self.app_path = str(Path(__file__).resolve().parent.parent / "web_app" / "app.py")

    def click(self, app, label):
        next(button for button in app.button if button.label == label).click().run()

    @patch("infrastructure.adapters.llm.groq_service.GroqService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_submission_sends_once_and_shows_exact_excerpts(self, load_posts, chat):
        load_posts.return_value = [self.post]
        chat.return_value = "Deniz mavidir."
        app = AppTest.from_file(self.app_path)
        app.secrets["GROQ_API_KEY"] = "test-key"
        app.run()
        app.text_input[0].set_value("deniz")
        self.click(app, "Sor")
        self.assertFalse(app.exception)
        chat.assert_called_once()
        excerpt = "Başlık: Deniz\nMetin: Deniz mavidir."
        self.assertIn(excerpt, chat.call_args.args[0][0]["content"])
        self.assertEqual(app.text[0].value, excerpt)
        self.assertTrue(any("Seçilen alıntılar" in expander.label for expander in app.expander))
        self.assertTrue(any("Deniz mavidir." in element.value for element in app.markdown))
        app.run()
        chat.assert_called_once()

    @patch("infrastructure.adapters.llm.groq_service.GroqService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_total_count_needs_no_groq_request(self, load_posts, chat):
        load_posts.return_value = [self.post]
        app = AppTest.from_file(self.app_path).run()
        app.text_input[0].set_value("Kaç yazı var?")
        self.click(app, "Sor")
        self.assertFalse(app.exception)
        self.assertTrue(any("1 yayımlanmış yazı yüklendi" in element.value for element in app.markdown))
        chat.assert_not_called()

    @patch("infrastructure.adapters.llm.groq_service.GroqService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_missing_secret_is_reported_without_request(self, load_posts, chat):
        load_posts.return_value = [self.post]
        app = AppTest.from_file(self.app_path).run()
        app.text_input[0].set_value("deniz")
        self.click(app, "Sor")
        self.assertFalse(app.exception)
        self.assertTrue(any("yapılandırılmamış" in element.value for element in app.error))
        chat.assert_not_called()

    @patch("infrastructure.adapters.llm.groq_service.GroqService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_provider_error_is_visible_and_excerpts_are_retained(self, load_posts, chat):
        load_posts.return_value = [self.post]
        chat.side_effect = RuntimeError("Groq quota or rate limit reached.")
        app = AppTest.from_file(self.app_path)
        app.secrets["GROQ_API_KEY"] = "test-key"
        app.run()
        app.text_input[0].set_value("deniz")
        self.click(app, "Sor")
        self.assertFalse(app.exception)
        self.assertTrue(any("başarısız oldu" in element.value for element in app.error))
        self.assertTrue(any("quota or rate limit" in element.value for element in app.caption))
        self.assertIn("Deniz mavidir.", app.text[0].value)
        chat.assert_called_once()

    @patch("infrastructure.adapters.llm.groq_service.GroqService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_turkish_topic_count_is_not_mistaken_for_total(self, load_posts, chat):
        load_posts.return_value = [self.post]
        chat.return_value = "Bir yanıt."
        app = AppTest.from_file(self.app_path)
        app.secrets["GROQ_API_KEY"] = "test-key"
        app.run()
        app.text_input[0].set_value("Deniz hakkında kaç yazı var?")
        self.click(app, "Sor")
        self.assertFalse(app.exception)
        self.assertIn("Deniz mavidir.", app.text[0].value)
        self.assertFalse(any("1 yayımlanmış yazı yüklendi." in element.value for element in app.markdown))
        chat.assert_called_once()

    @patch("infrastructure.adapters.llm.groq_service.GroqService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_no_match_does_not_send_request(self, load_posts, chat):
        load_posts.return_value = [
            PublishedPost("Yüzleşme", "https://opinionpickle.com/sanrilar/yuzlesme/", "Bir hikaye.")
        ]
        app = AppTest.from_file(self.app_path).run()
        app.text_input[0].set_value("yüzleşmek")
        self.click(app, "Sor")
        self.assertFalse(app.exception)
        self.assertTrue(any("Eşleşen yazı bulunamadı" in element.value for element in app.warning))
        self.assertTrue(any("yazımını kontrol edin" in element.value for element in app.warning))
        chat.assert_not_called()


if __name__ == "__main__":
    unittest.main()
