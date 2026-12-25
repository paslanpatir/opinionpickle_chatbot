"""Gemini text generation adapter for the local chatbot."""

import json
import re
from typing import Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from ports.llm.llm_service_port import LLMServicePort


class GeminiService(LLMServicePort):
    def __init__(self, api_key: str, model: str):
        if not api_key.strip():
            raise ValueError("GEMINI_API_KEY is required.")
        if not re.fullmatch(r"[a-zA-Z0-9._-]+", model):
            raise ValueError("Provide a valid Gemini model ID.")
        self.api_key = api_key
        self.model = model

    def chat(self, messages: List[Dict[str, str]], system_prompt: Optional[str] = None) -> str:
        contents = []
        for message in messages:
            if message.get("role") not in ("user", "assistant") or not message.get("content"):
                raise ValueError("Messages must have a user or assistant role and content.")
            role = "model" if message["role"] == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": message["content"]}]})
        if not contents:
            raise ValueError("At least one message is required.")

        payload = {"contents": contents, "generationConfig": {"maxOutputTokens": 1024}}
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}
        request = Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": self.api_key},
            method="POST",
        )
        try:
            with urlopen(request, timeout=60) as response:
                data = json.load(response)
        except HTTPError as exc:
            if exc.code == 429:
                raise RuntimeError("Gemini quota or rate limit reached. No paid fallback was attempted.") from exc
            raise RuntimeError(f"Gemini request failed with HTTP {exc.code}.") from exc
        except URLError as exc:
            raise RuntimeError("Could not connect to Gemini.") from exc
        except (ValueError, UnicodeDecodeError) as exc:
            raise RuntimeError("Gemini returned an invalid response.") from exc

        if not isinstance(data, dict):
            raise RuntimeError("Gemini returned an invalid response.")
        candidates = data.get("candidates", [])
        if not candidates:
            raise RuntimeError("Gemini returned no answer; the request may have been blocked.")
        parts = candidates[0].get("content", {}).get("parts", [])
        text = "\n".join(part["text"] for part in parts if isinstance(part.get("text"), str)).strip()
        if not text:
            raise RuntimeError("Gemini returned an empty answer.")
        return text

    def generate_embedding(self, text: str) -> List[float]:
        raise NotImplementedError("This local prototype does not use Gemini embeddings.")
