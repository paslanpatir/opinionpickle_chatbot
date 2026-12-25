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
    def test_preview_requires_approval_and_can_be_cancelled(self, load_posts, chat):
        load_posts.return_value = [self.post]
        app = AppTest.from_file(self.app_path).run()
        app.text_input[0].set_value("deniz")
        self.click(app, "Find posts")
        self.assertFalse(app.exception)
        self.assertIn("Deniz mavidir.", app.text[0].value)
        chat.assert_not_called()
        self.click(app, "Cancel")
        self.assertFalse(app.exception)
        self.assertFalse(app.text)
        chat.assert_not_called()

    @patch("infrastructure.adapters.llm.groq_service.GroqService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_approval_sends_previewed_context_and_shows_answer(self, load_posts, chat):
        load_posts.return_value = [self.post]
        chat.return_value = "Deniz mavidir."
        app = AppTest.from_file(self.app_path)
        app.secrets["GROQ_API_KEY"] = "test-key"
        app.run()
        app.text_input[0].set_value("deniz")
        self.click(app, "Find posts")
        self.click(app, "Send question and excerpts to Groq")
        self.assertFalse(app.exception)
        chat.assert_called_once()
        self.assertIn("Title: Deniz\nText: Deniz mavidir.", chat.call_args.args[0][0]["content"])
        self.assertTrue(any("Deniz mavidir." in element.value for element in app.markdown))
        app.run()
        chat.assert_called_once()

    @patch("infrastructure.adapters.llm.groq_service.GroqService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_total_count_needs_no_groq_request(self, load_posts, chat):
        load_posts.return_value = [self.post]
        app = AppTest.from_file(self.app_path).run()
        app.text_input[0].set_value("how many posts do we have")
        self.click(app, "Find posts")
        self.assertFalse(app.exception)
        self.assertTrue(any("1 published post loaded" in element.value for element in app.markdown))
        chat.assert_not_called()

    @patch("infrastructure.adapters.llm.groq_service.GroqService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_missing_secret_is_reported_without_request(self, load_posts, chat):
        load_posts.return_value = [self.post]
        app = AppTest.from_file(self.app_path).run()
        app.text_input[0].set_value("deniz")
        self.click(app, "Find posts")
        self.click(app, "Send question and excerpts to Groq")
        self.assertFalse(app.exception)
        self.assertTrue(any("not configured" in element.value for element in app.error))
        chat.assert_not_called()

    @patch("infrastructure.adapters.llm.groq_service.GroqService.chat")
    @patch("local_blog_chat.load_published_posts")
    def test_provider_error_is_visible_and_preview_is_retained(self, load_posts, chat):
        load_posts.return_value = [self.post]
        chat.side_effect = RuntimeError("Groq quota or rate limit reached.")
        app = AppTest.from_file(self.app_path)
        app.secrets["GROQ_API_KEY"] = "test-key"
        app.run()
        app.text_input[0].set_value("deniz")
        self.click(app, "Find posts")
        self.click(app, "Send question and excerpts to Groq")
        self.assertFalse(app.exception)
        self.assertTrue(any("quota or rate limit" in element.value for element in app.error))
        self.assertIn("Deniz mavidir.", app.text[0].value)
        chat.assert_called_once()


if __name__ == "__main__":
    unittest.main()
