"""Gemini text generation adapter for the local chatbot."""

import json
import logging
import re
from typing import Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from ports.llm.llm_service_port import LLMServicePort


logger = logging.getLogger(__name__)

HTTP_ERROR_MEANINGS = {
    400: "Geçersiz istek veya model ayarı.",
    401: "Kimlik doğrulaması başarısız; API anahtarını kontrol edin.",
    403: "Erişim reddedildi; proje ve model izinlerini kontrol edin.",
    404: "Model veya API adresi bulunamadı.",
    408: "İstek zaman aşımına uğradı.",
    429: "Gemini quota or rate limit reached; kota veya hız sınırı aşılmış olabilir.",
    500: "Gemini sunucusunda dahili bir hata oluştu.",
    502: "Gemini hizmetinden geçersiz bir yanıt alındı.",
    503: "Gemini hizmeti geçici olarak kullanılamıyor veya yoğun olabilir.",
    504: "Gemini hizmetinden zamanında yanıt alınamadı.",
}

KNOWN_ERROR_STATUSES = {
    "INVALID_ARGUMENT", "FAILED_PRECONDITION", "UNAUTHENTICATED",
    "PERMISSION_DENIED", "NOT_FOUND", "RESOURCE_EXHAUSTED",
    "INTERNAL", "UNAVAILABLE", "DEADLINE_EXCEEDED",
}
MAX_ERROR_BODY_BYTES = 16384


def describe_error_response(exc: HTTPError) -> str:
    try:
        body = exc.read(MAX_ERROR_BODY_BYTES + 1)
    except (OSError, ValueError):
        return "Hata yanıtı okunamadı."
    if not body:
        return "Hata yanıtı boş."
    if len(body) > MAX_ERROR_BODY_BYTES:
        return "Hata yanıtı incelenemeyecek kadar büyük."
    try:
        data = json.loads(body)
    except (ValueError, UnicodeDecodeError, RecursionError):
        return "Hata yanıtı geçerli JSON değil."
    if not isinstance(data, dict) or not isinstance(data.get("error"), dict):
        return "Hata yanıtı beklenen biçimde değil."
    error = data["error"]
    if type(error.get("code")) is not int or error["code"] != exc.code:
        return "Hata yanıtındaki kod HTTP koduyla eşleşmiyor veya eksik."
    status = error.get("status")
    if not isinstance(status, str) or status not in KNOWN_ERROR_STATUSES:
        return "Hata yanıtında bilinen bir durum kodu bulunamadı."
    return f"Yanıtta bildirilen durum: {status}."


class GeminiService(LLMServicePort):
    def __init__(
        self, api_key: str, model: str, *, max_output_tokens: int = 1024,
        thinking_level: Optional[str] = None,
    ):
        if not api_key.strip():
            raise ValueError("GEMINI_API_KEY is required.")
        if not re.fullmatch(r"[a-zA-Z0-9._-]+", model):
            raise ValueError("Provide a valid Gemini model ID.")
        if max_output_tokens < 1:
            raise ValueError("max_output_tokens must be positive.")
        if thinking_level not in (None, "LOW", "MEDIUM", "HIGH"):
            raise ValueError("Invalid Gemini thinking level.")
        self.api_key = api_key
        self.model = model
        self.max_output_tokens = max_output_tokens
        self.thinking_level = thinking_level

    def chat(self, messages: List[Dict[str, str]], system_prompt: Optional[str] = None) -> str:
        contents = []
        for message in messages:
            if message.get("role") not in ("user", "assistant") or not message.get("content"):
                raise ValueError("Messages must have a user or assistant role and content.")
            role = "model" if message["role"] == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": message["content"]}]})
        if not contents:
            raise ValueError("At least one message is required.")

        generation_config: Dict[str, object] = {"maxOutputTokens": self.max_output_tokens}
        if self.thinking_level:
            generation_config["thinkingConfig"] = {"thinkingLevel": self.thinking_level}
        payload = {"contents": contents, "generationConfig": generation_config}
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
            meaning = HTTP_ERROR_MEANINGS.get(exc.code, "Gemini isteği beklenmeyen bir HTTP hatasıyla başarısız oldu.")
            diagnostic = describe_error_response(exc)
            message = f"Gemini HTTP {exc.code}: {meaning} {diagnostic}"
            logger.warning("%s", message)
            raise RuntimeError(message) from exc
        except TimeoutError as exc:
            message = "Gemini zaman aşımı: Servisten zamanında yanıt alınamadı."
            logger.warning("%s", message)
            raise RuntimeError(message) from exc
        except URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                message = "Gemini zaman aşımı: Servise zamanında bağlanılamadı."
            else:
                message = "Gemini bağlantı hatası: Servise bağlanılamadı."
            logger.warning("%s", message)
            raise RuntimeError(message) from exc
        except (ValueError, UnicodeDecodeError) as exc:
            raise RuntimeError("Gemini returned an invalid response.") from exc

        if not isinstance(data, dict):
            raise RuntimeError("Gemini returned an invalid response.")
        candidates = data.get("candidates", [])
        if not candidates:
            raise RuntimeError("Gemini returned no answer; the request may have been blocked.")
        candidate = candidates[0]
        finish_reason = candidate.get("finishReason")
        if finish_reason and finish_reason != "STOP":
            raise RuntimeError(f"Gemini did not complete its answer: {finish_reason}.")
        parts = candidate.get("content", {}).get("parts", [])
        text = "\n".join(part["text"] for part in parts if isinstance(part.get("text"), str)).strip()
        if not text:
            raise RuntimeError("Gemini returned an empty answer.")
        return text

    def generate_embedding(self, text: str) -> List[float]:
        raise NotImplementedError("This local prototype does not use Gemini embeddings.")
