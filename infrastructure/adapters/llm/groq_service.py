"""Groq text generation adapter for the local chatbot."""

import json
from typing import Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from ports.llm.llm_service_port import LLMServicePort


class GroqService(LLMServicePort):
    def __init__(self, api_key: str, model: str):
        if not api_key.strip():
            raise ValueError("GROQ_API_KEY is required.")
        if not model.strip():
            raise ValueError("Provide a Groq model ID.")
        self.api_key = api_key
        self.model = model

    def chat(self, messages: List[Dict[str, str]], system_prompt: Optional[str] = None) -> str:
        if not messages or any(
            message.get("role") not in ("user", "assistant") or not message.get("content")
            for message in messages
        ):
            raise ValueError("Messages must have a user or assistant role and content.")
        request_messages = list(messages)
        if system_prompt:
            request_messages.insert(0, {"role": "system", "content": system_prompt})
        payload = {
            "model": self.model,
            "messages": request_messages,
            "max_completion_tokens": 1024,
        }
        request = Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "User-Agent": "OpinionPickleLocalChat/1.0",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=60) as response:
                data = json.load(response)
        except HTTPError as exc:
            if exc.code == 429:
                raise RuntimeError("Groq quota or rate limit reached. No paid fallback was attempted.") from exc
            if exc.code == 403:
                error_code = None
                if exc.fp is not None:
                    try:
                        error_data = json.loads(exc.read(8192))
                        if isinstance(error_data, dict) and isinstance(error_data.get("error"), dict):
                            error_code = error_data["error"].get("code")
                    except (OSError, ValueError, UnicodeDecodeError):
                        pass
                if error_code == "model_permission_blocked_org":
                    raise RuntimeError("Groq HTTP 403: check organization model permissions.") from exc
                if error_code == "model_permission_blocked_project":
                    raise RuntimeError("Groq HTTP 403: check project model permissions.") from exc
                raise RuntimeError(
                    "Groq HTTP 403: request forbidden. Check Groq logs and model permissions."
                ) from exc
            raise RuntimeError(f"Groq request failed with HTTP {exc.code}.") from exc
        except URLError as exc:
            raise RuntimeError("Could not connect to Groq.") from exc
        except (ValueError, UnicodeDecodeError) as exc:
            raise RuntimeError("Groq returned an invalid response.") from exc

        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("Groq returned an invalid response.") from exc
        if not isinstance(text, str) or not text.strip():
            raise RuntimeError("Groq returned an empty answer.")
        return text.strip()

    def generate_embedding(self, text: str) -> List[float]:
        raise NotImplementedError("This local prototype does not use Groq embeddings.")
