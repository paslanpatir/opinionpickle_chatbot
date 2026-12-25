import contextlib
from io import BytesIO, StringIO
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

import local_blog_chat
from infrastructure.adapters.llm.gemini_service import GeminiService
from infrastructure.adapters.llm.groq_service import GroqService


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

    def test_local_sitemap_only_includes_local_posts_in_selected_sections(self):
        sitemap = b"""<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <url><loc>http://localhost:1313/sanrilar/bir-yazi/</loc></url>
          <url><loc>http://localhost:1313/sanrilar/</loc></url>
          <url><loc>http://localhost:1313/tags/test/</loc></url>
          <url><loc>https://opinionpickle.com/sanrilar/bir-yazi/</loc></url>
          <url><loc>http://localhost:1313.evil.test/sanrilar/bir-yazi/</loc></url>
        </urlset>"""
        self.assertEqual(
            local_blog_chat.published_post_urls(sitemap, local_site=True),
            ["http://localhost:1313/sanrilar/bir-yazi/"],
        )

    @patch("local_blog_chat.build_opener")
    def test_local_reader_rejects_external_urls_and_redirects(self, build_opener):
        with self.assertRaises(ValueError):
            local_blog_chat.read_live_page("https://opinionpickle.com/sanrilar/test/", local_site=True)
        build_opener.assert_not_called()
        build_opener.return_value.open.side_effect = HTTPError(
            "http://localhost:1313/sanrilar/test/", 302, "redirect", {}, None
        )
        with self.assertRaisesRegex(RuntimeError, "HTTP 302"):
            local_blog_chat.read_live_page("http://localhost:1313/sanrilar/test/", local_site=True)
        handler = build_opener.call_args.args[0]
        self.assertIsNone(handler.redirect_request(None, None, 302, "", {}, "https://example.test/"))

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

    @patch("local_blog_chat.GroqService")
    @patch("local_blog_chat.load_published_posts")
    def test_groq_requires_confirmation_before_network(self, load_posts, service):
        with contextlib.redirect_stdout(StringIO()):
            result = local_blog_chat.main(["--enable-groq"])
        self.assertEqual(result, 2)
        service.assert_not_called()
        load_posts.assert_not_called()

    @patch("local_blog_chat.load_published_posts")
    def test_groq_requires_key_before_loading_posts(self, load_posts):
        with (
            patch.dict("os.environ", {}, clear=True),
            patch("pathlib.Path.read_text", side_effect=FileNotFoundError),
            contextlib.redirect_stderr(StringIO()),
        ):
            result = local_blog_chat.main(["--enable-groq", "--confirm-free-tier"])
        self.assertEqual(result, 1)
        load_posts.assert_not_called()

    @patch("pathlib.Path.read_text", return_value="# credentials\ngroq\nfile-key\nfile-model\n")
    def test_groq_credentials_file_and_model_override(self, read_text):
        with patch.dict("os.environ", {}, clear=True):
            self.assertEqual(local_blog_chat.groq_credentials(None), ("file-key", "file-model"))
            self.assertEqual(local_blog_chat.groq_credentials("chosen-model"), ("file-key", "chosen-model"))

    @patch("pathlib.Path.read_text")
    def test_groq_environment_takes_precedence_over_file(self, read_text):
        with patch.dict("os.environ", {"GROQ_API_KEY": "env-key", "GROQ_MODEL": "env-model"}, clear=True):
            self.assertEqual(local_blog_chat.groq_credentials(None), ("env-key", "env-model"))
            self.assertEqual(local_blog_chat.groq_credentials("chosen-model"), ("env-key", "chosen-model"))
        read_text.assert_not_called()

    @patch("pathlib.Path.read_text", return_value="other-provider\nfile-key\n")
    @patch("local_blog_chat.load_published_posts")
    def test_invalid_groq_credentials_file_stops_before_network(self, load_posts, read_text):
        with patch.dict("os.environ", {}, clear=True), contextlib.redirect_stderr(StringIO()) as output:
            result = local_blog_chat.main(["--enable-groq", "--confirm-free-tier"])
        self.assertEqual(result, 1)
        self.assertIn("must contain groq", output.getvalue())
        load_posts.assert_not_called()

    @patch("local_blog_chat.GroqService")
    @patch("local_blog_chat.load_published_posts")
    def test_groq_chat_uses_default_model_and_caps_requests(self, load_posts, service):
        post = local_blog_chat.PublishedPost(
            "Deniz", "https://opinionpickle.com/sanrilar/deniz/", "Deniz mavidir."
        )
        load_posts.return_value = [post]
        service.return_value.chat.return_value = "Deniz mavidir."
        output = StringIO()
        with (
            patch.dict("os.environ", {"GROQ_API_KEY": "test-key"}, clear=True),
            patch("builtins.input", side_effect=["deniz", "deniz"]),
            contextlib.redirect_stdout(output),
        ):
            result = local_blog_chat.main([
                "--enable-groq", "--confirm-free-tier", "--max-requests", "1",
            ])
        self.assertEqual(result, 0)
        service.assert_called_once_with("test-key", "openai/gpt-oss-20b")
        self.assertEqual(service.return_value.chat.call_count, 1)
        self.assertIn(post.url, output.getvalue())
        self.assertIn("sent to Groq", output.getvalue())
        self.assertIn("request limit", output.getvalue())

    @patch("local_blog_chat.GroqService")
    @patch("local_blog_chat.load_published_posts")
    def test_local_site_opt_in_warns_and_returns_local_links(self, load_posts, service):
        post = local_blog_chat.PublishedPost(
            "Deniz", "http://localhost:1313/sanrilar/deniz/", "Deniz mavidir."
        )
        load_posts.return_value = [post]
        service.return_value.chat.return_value = "Deniz mavidir."
        output = StringIO()
        with (
            patch.dict("os.environ", {"GROQ_API_KEY": "test-key"}, clear=True),
            patch("builtins.input", side_effect=["deniz", "quit"]),
            contextlib.redirect_stdout(output),
        ):
            result = local_blog_chat.main(["--enable-groq", "--confirm-free-tier", "--local-site"])
        self.assertEqual(result, 0)
        load_posts.assert_called_once_with(True)
        self.assertIn("unpublished drafts", output.getvalue())
        self.assertIn("sent to Groq", output.getvalue())
        self.assertIn(post.url, output.getvalue())
        service.return_value.chat.assert_called_once()

    @patch("local_blog_chat.GroqService")
    @patch("local_blog_chat.load_published_posts")
    def test_total_post_count_is_answered_without_an_api_request(self, load_posts, service):
        load_posts.return_value = [
            local_blog_chat.PublishedPost("Deniz", "http://localhost:1313/sanrilar/deniz/", "Deniz mavidir."),
            local_blog_chat.PublishedPost("Aşk", "http://localhost:1313/sanrilar/ask/", "Bir hikaye."),
        ]
        output = StringIO()
        with (
            patch.dict("os.environ", {"GROQ_API_KEY": "test-key"}, clear=True),
            patch("builtins.input", side_effect=["how many posts do we have", "How many posts are there?", "quit"]),
            contextlib.redirect_stdout(output),
        ):
            result = local_blog_chat.main(["--enable-groq", "--confirm-free-tier", "--local-site"])
        self.assertEqual(result, 0)
        self.assertEqual(output.getvalue().count("There are 2 local posts loaded."), 2)
        service.return_value.chat.assert_not_called()

    @patch("local_blog_chat.GroqService")
    @patch("local_blog_chat.load_published_posts")
    def test_topic_count_question_is_not_mistaken_for_total_count(self, load_posts, service):
        load_posts.return_value = [
            local_blog_chat.PublishedPost("Aşk", "http://localhost:1313/sanrilar/ask/", "Bir hikaye."),
        ]
        service.return_value.chat.return_value = "An answer."
        output = StringIO()
        with (
            patch.dict("os.environ", {"GROQ_API_KEY": "test-key"}, clear=True),
            patch("builtins.input", side_effect=["how many posts do we have about aşk", "quit"]),
            contextlib.redirect_stdout(output),
        ):
            result = local_blog_chat.main(["--enable-groq", "--confirm-free-tier", "--local-site"])
        self.assertEqual(result, 0)
        self.assertNotIn("There is 1 local post loaded.", output.getvalue())
        service.return_value.chat.assert_called_once()

    @patch("local_blog_chat.GroqService")
    @patch("local_blog_chat.load_published_posts")
    def test_preview_approves_exact_excerpts_and_cancel_does_not_spend_request(self, load_posts, service):
        text = "deniz " + "x" * 3994 + "beyond-limit"
        load_posts.return_value = [
            local_blog_chat.PublishedPost("Deniz", "http://localhost:1313/sanrilar/deniz/", text),
        ]
        service.return_value.chat.return_value = "An answer."
        output = StringIO()
        with (
            patch.dict("os.environ", {"GROQ_API_KEY": "test-key"}, clear=True),
            patch("builtins.input", side_effect=["deniz", "no", "deniz", "yes", "quit"]),
            contextlib.redirect_stdout(output),
        ):
            result = local_blog_chat.main([
                "--enable-groq", "--confirm-free-tier", "--local-site", "--preview-excerpts",
                "--max-requests", "1",
            ])
        self.assertEqual(result, 0)
        excerpt = f"Title: Deniz\nText: {text[:4000]}"
        self.assertEqual(output.getvalue().count(excerpt), 2)
        self.assertIn("Not sent.", output.getvalue())
        self.assertNotIn("beyond-limit", output.getvalue())
        service.return_value.chat.assert_called_once()
        self.assertIn(excerpt, service.return_value.chat.call_args.args[0][0]["content"])
        self.assertNotIn("beyond-limit", service.return_value.chat.call_args.args[0][0]["content"])

    @patch("local_blog_chat.GroqService")
    @patch("local_blog_chat.load_published_posts")
    def test_preview_eof_does_not_send_request(self, load_posts, service):
        load_posts.return_value = [
            local_blog_chat.PublishedPost("Deniz", "http://localhost:1313/sanrilar/deniz/", "Deniz mavidir."),
        ]
        output = StringIO()
        with (
            patch.dict("os.environ", {"GROQ_API_KEY": "test-key"}, clear=True),
            patch("builtins.input", side_effect=["deniz", EOFError]),
            contextlib.redirect_stdout(output),
        ):
            result = local_blog_chat.main([
                "--enable-groq", "--confirm-free-tier", "--local-site", "--preview-excerpts",
            ])
        self.assertEqual(result, 0)
        self.assertIn("Not sent.", output.getvalue())
        service.return_value.chat.assert_not_called()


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
        self.assertEqual(json.loads(request.data)["generationConfig"], {"maxOutputTokens": 1024})

    @patch("infrastructure.adapters.llm.gemini_service.urlopen")
    def test_quota_failure_does_not_retry(self, urlopen):
        urlopen.side_effect = HTTPError("https://example.test", 429, "quota", {}, None)
        service = GeminiService("test-key", "test-model")
        with self.assertRaisesRegex(RuntimeError, "quota or rate limit"):
            service.chat([{"role": "user", "content": "test"}])
        self.assertEqual(urlopen.call_count, 1)

    @patch("infrastructure.adapters.llm.gemini_service.urlopen")
    def test_http_errors_include_safe_meaning_and_are_logged(self, urlopen):
        service = GeminiService("secret-key", "test-model")
        for code, meaning in ((429, "kota veya hız"), (503, "geçici olarak"), (418, "beklenmeyen")):
            with self.subTest(code=code):
                urlopen.side_effect = HTTPError(
                    "https://example.test/secret-key", code, "secret-key", {},
                    BytesIO(b"secret-key private prompt"),
                )
                with self.assertLogs("infrastructure.adapters.llm.gemini_service", level="WARNING") as logs:
                    with self.assertRaises(RuntimeError) as error:
                        service.chat([{"role": "user", "content": "private prompt"}])
                self.assertIn(f"HTTP {code}", str(error.exception))
                self.assertIn(meaning, str(error.exception))
                self.assertIn(meaning, logs.output[0])
                for text in (str(error.exception), logs.output[0]):
                    self.assertNotIn("secret-key", text)
                    self.assertNotIn("private prompt", text)
        self.assertEqual(urlopen.call_count, 3)

    @patch("infrastructure.adapters.llm.gemini_service.urlopen")
    def test_http_error_diagnostics_are_bounded_and_do_not_leak_response(self, urlopen):
        class UnreadableBody(BytesIO):
            def read(self, size=-1):
                raise OSError("secret-key private prompt")

        service = GeminiService("secret-key", "test-model")
        cases = (
            (BytesIO(b'{"error":{"code":503,"status":"UNAVAILABLE","message":"secret-key private prompt"}}'),
             "Yanıtta bildirilen durum: UNAVAILABLE"),
            (BytesIO(b'{"error":{"code":429,"status":"UNAVAILABLE"}}'), "HTTP koduyla eşleşmiyor"),
            (BytesIO(b'{"error":{"code":503,"status":"secret-key"}}'), "bilinen bir durum kodu bulunamadı"),
            (BytesIO(b"secret-key private prompt"), "geçerli JSON değil"),
            (BytesIO(b"x" * 16385), "incelenemeyecek kadar büyük"),
            (BytesIO(), "yanıtı boş"),
            (UnreadableBody(), "yanıtı okunamadı"),
        )
        for body, expected in cases:
            with self.subTest(expected=expected):
                urlopen.side_effect = HTTPError("https://example.test", 503, "error", {}, body)
                with self.assertLogs("infrastructure.adapters.llm.gemini_service", level="WARNING") as logs:
                    with self.assertRaises(RuntimeError) as error:
                        service.chat([{"role": "user", "content": "private prompt"}])
                self.assertIn(expected, str(error.exception))
                self.assertIn(expected, logs.output[0])
                for text in (str(error.exception), logs.output[0]):
                    self.assertNotIn("secret-key", text)
                    self.assertNotIn("private prompt", text)
        self.assertEqual(urlopen.call_count, len(cases))

    @patch("infrastructure.adapters.llm.gemini_service.urlopen")
    def test_timeout_and_connection_errors_are_distinguished(self, urlopen):
        service = GeminiService("test-key", "test-model")
        cases = (
            (TimeoutError("read timed out"), "zaman aşımı"),
            (URLError(TimeoutError("connection timed out")), "zaman aşımı"),
            (URLError("unavailable"), "bağlantı hatası"),
        )
        for exception, meaning in cases:
            with self.subTest(exception=exception):
                urlopen.side_effect = exception
                with self.assertLogs("infrastructure.adapters.llm.gemini_service", level="WARNING") as logs:
                    with self.assertRaises(RuntimeError) as error:
                        service.chat([{"role": "user", "content": "test"}])
                self.assertIn(meaning, str(error.exception))
                self.assertIn(meaning, logs.output[0])

    @patch("infrastructure.adapters.llm.gemini_service.urlopen")
    def test_incomplete_answer_is_reported_instead_of_returning_partial_text(self, urlopen):
        body = {"candidates": [{"finishReason": "MAX_TOKENS", "content": {"parts": [{"text": "partial"}]}}]}
        urlopen.return_value.__enter__.return_value = BytesIO(json.dumps(body).encode())
        service = GeminiService("test-key", "gemini-3.8-flash", max_output_tokens=8192, thinking_level="LOW")
        with self.assertRaisesRegex(RuntimeError, "MAX_TOKENS"):
            service.chat([{"role": "user", "content": "test"}])


class GroqServiceTests(unittest.TestCase):
    @patch("infrastructure.adapters.llm.groq_service.urlopen")
    def test_response_and_request_format(self, urlopen):
        body = {"choices": [{"message": {"content": "Merhaba"}}]}
        urlopen.return_value.__enter__.return_value = BytesIO(json.dumps(body).encode())
        service = GroqService("test-key", "openai/gpt-oss-20b")
        self.assertEqual(service.chat([{"role": "user", "content": "Merhaba"}]), "Merhaba")
        request = urlopen.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(request.full_url, "https://api.groq.com/openai/v1/chat/completions")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-key")
        self.assertEqual(request.get_header("User-agent"), "OpinionPickleLocalChat/1.0")
        self.assertEqual(payload["model"], "openai/gpt-oss-20b")
        self.assertEqual(payload["messages"], [{"role": "user", "content": "Merhaba"}])
        self.assertEqual(payload["max_completion_tokens"], 1024)

    @patch("infrastructure.adapters.llm.groq_service.urlopen")
    def test_quota_failure_does_not_retry(self, urlopen):
        urlopen.side_effect = HTTPError("https://example.test", 429, "quota", {}, None)
        service = GroqService("test-key", "openai/gpt-oss-20b")
        with self.assertRaisesRegex(RuntimeError, "quota or rate limit"):
            service.chat([{"role": "user", "content": "test"}])
        self.assertEqual(urlopen.call_count, 1)

    @patch("infrastructure.adapters.llm.groq_service.urlopen")
    def test_model_permission_error_identifies_project_block(self, urlopen):
        body = b'{"error":{"code":"model_permission_blocked_project"}}'
        urlopen.side_effect = HTTPError("https://example.test", 403, "forbidden", {}, BytesIO(body))
        service = GroqService("test-key", "openai/gpt-oss-20b")
        with self.assertRaisesRegex(RuntimeError, "project.*model permissions"):
            service.chat([{"role": "user", "content": "test"}])
        self.assertEqual(urlopen.call_count, 1)

    @patch("infrastructure.adapters.llm.groq_service.urlopen")
    def test_unknown_forbidden_error_does_not_expose_response(self, urlopen):
        body = b'{"error":{"message":"private response detail","code":"unknown"}}'
        urlopen.side_effect = HTTPError("https://example.test", 403, "forbidden", {}, BytesIO(body))
        service = GroqService("test-key", "openai/gpt-oss-20b")
        with self.assertRaises(RuntimeError) as error:
            service.chat([{"role": "user", "content": "test"}])
        self.assertIn("HTTP 403", str(error.exception))
        self.assertNotIn("private response detail", str(error.exception))

    @patch("infrastructure.adapters.llm.groq_service.urlopen")
    def test_invalid_response_is_reported(self, urlopen):
        urlopen.return_value.__enter__.return_value = BytesIO(b'{"choices": []}')
        service = GroqService("test-key", "openai/gpt-oss-20b")
        with self.assertRaisesRegex(RuntimeError, "invalid response"):
            service.chat([{"role": "user", "content": "test"}])


if __name__ == "__main__":
    unittest.main()
