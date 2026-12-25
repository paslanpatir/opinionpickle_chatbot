import contextlib
from io import BytesIO, StringIO
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import local_blog_chat
from infrastructure.adapters.llm.gemini_service import GeminiService


class LocalBlogChatTests(unittest.TestCase):
    def test_sitemap_includes_only_blog_posts_in_public_sections(self):
        sitemap = b"""<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <url><loc>http://opinionpickle.com/sanrilar/bir-yazi/</loc></url>
          <url><loc>https://opinionpickle.com/sanrilar/</loc></url>
          <url><loc>https://opinionpickle.com/uncategorized/draft/</loc></url>
          <url><loc>https://other.example/sanrilar/bir-yazi/</loc></url>
        </urlset>"""
        self.assertEqual(
            local_blog_chat.published_post_urls(sitemap),
            ["https://opinionpickle.com/sanrilar/bir-yazi/"],
        )

    def test_parses_nested_post_content_without_scripts(self):
        parser = local_blog_chat.PostParser()
        parser.feed(
            '<h1 class="post-title">Bir <span>Yazi</span></h1>'
            '<div class="post-content"><p>Deniz <em>mavi</em>.</p>'
            '<img src="x"><script>ignore me</script><p>Son.</p></div>'
            '<footer>not part of post</footer>'
        )
        self.assertEqual(" ".join(parser.title_parts), "Bir  Yazi")
        body = " ".join(parser.body_parts)
        self.assertIn("Deniz", body)
        self.assertIn("Son.", body)
        self.assertNotIn("ignore me", body)
        self.assertNotIn("not part of post", body)

    def test_keyword_search_handles_turkish_characters(self):
        posts = [
            local_blog_chat.PublishedPost("Aşk", "https://opinionpickle.com/sanrilar/ask/", "Bir hikaye"),
            local_blog_chat.PublishedPost("Deniz", "https://opinionpickle.com/sanrilar/deniz/", "Mavi su"),
        ]
        self.assertEqual(local_blog_chat.find_posts("ASK", posts), [posts[0]])
        self.assertEqual(local_blog_chat.find_posts("dag", posts), [])

    @patch("local_blog_chat.load_published_posts")
    @patch("local_blog_chat.GeminiService")
    def test_disabled_by_default_without_network(self, service, load_posts):
        with contextlib.redirect_stdout(StringIO()):
            result = local_blog_chat.main([])
        self.assertEqual(result, 2)
        service.assert_not_called()
        load_posts.assert_not_called()

    @patch("local_blog_chat.load_published_posts")
    def test_explicit_opt_in_still_requires_a_key_before_loading_posts(self, load_posts):
        with patch.dict("os.environ", {}, clear=True), contextlib.redirect_stderr(StringIO()):
            result = local_blog_chat.main(["--enable-gemini", "--confirm-free-tier", "--model", "test-model"])
        self.assertEqual(result, 1)
        load_posts.assert_not_called()

    @patch("local_blog_chat.GeminiService")
    @patch("local_blog_chat.load_published_posts")
    def test_chat_prints_verified_links_and_caps_requests(self, load_posts, service):
        post = local_blog_chat.PublishedPost(
            "Deniz", "https://opinionpickle.com/sanrilar/deniz/", "Deniz mavidir."
        )
        load_posts.return_value = [post]
        service.return_value.chat.return_value = "Deniz mavidir."
        output = StringIO()
        with (
            patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"}, clear=True),
            patch("builtins.input", side_effect=["deniz", "deniz"]),
            contextlib.redirect_stdout(output),
        ):
            result = local_blog_chat.main([
                "--enable-gemini", "--confirm-free-tier", "--model", "test-model",
                "--max-requests", "1",
            ])
        self.assertEqual(result, 0)
        self.assertIn(post.url, output.getvalue())
        self.assertIn("request limit", output.getvalue())
        self.assertEqual(service.return_value.chat.call_count, 1)


class GeminiServiceTests(unittest.TestCase):
    @patch("infrastructure.adapters.llm.gemini_service.urlopen")
    def test_response_and_request_format(self, urlopen):
        body = {"candidates": [{"content": {"parts": [{"text": "Merhaba"}]}}]}
        urlopen.return_value.__enter__.return_value = BytesIO(json.dumps(body).encode())
        service = GeminiService("test-key", "test-model")
        self.assertEqual(service.chat([{"role": "user", "content": "Merhaba"}]), "Merhaba")
        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_header("X-goog-api-key"), "test-key")
        self.assertIn("/models/test-model:generateContent", request.full_url)

    @patch("infrastructure.adapters.llm.gemini_service.urlopen")
    def test_quota_failure_does_not_retry(self, urlopen):
        urlopen.side_effect = HTTPError("https://example.test", 429, "quota", {}, None)
        service = GeminiService("test-key", "test-model")
        with self.assertRaisesRegex(RuntimeError, "quota or rate limit"):
            service.chat([{"role": "user", "content": "test"}])
        self.assertEqual(urlopen.call_count, 1)


if __name__ == "__main__":
    unittest.main()
