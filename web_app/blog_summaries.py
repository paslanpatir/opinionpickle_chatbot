"""Load author-provided summaries of published posts."""

from dataclasses import dataclass
import json
from pathlib import Path


SUMMARY_FILE = Path(__file__).resolve().parent.parent / "data" / "blog_summaries.json"


@dataclass(frozen=True)
class BlogSummary:
    url: str
    title: str
    summary: str
    keywords: tuple[str, ...]


def load_summaries(path: Path = SUMMARY_FILE) -> tuple[str, list[BlogSummary]]:
    try:
        document = path.read_text(encoding="utf-8")
        data = json.loads(document)
    except FileNotFoundError as exc:
        raise ValueError("Özet dosyası bulunamadı: data/blog_summaries.json") from exc
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Özet dosyası okunamadı veya geçerli JSON değil: {exc}") from exc

    if not isinstance(data, list) or not data:
        raise ValueError("Özet dosyası en az bir yazı içeren bir JSON listesi olmalıdır.")

    summaries = []
    seen = set()
    for number, item in enumerate(data, 1):
        if not isinstance(item, dict):
            raise ValueError(f"{number}. özet bir JSON nesnesi olmalıdır.")
        values = [item.get(key) for key in ("url", "title", "summary")]
        if any(not isinstance(value, str) or not value.strip() for value in values):
            raise ValueError(f"{number}. özetin url, title ve summary alanları boş olmayan metin olmalıdır.")
        url, title, summary = (value.strip() for value in values)
        if url in seen:
            raise ValueError(f"{number}. özetin URL'si birden fazla kez kullanılmış: {url}")
        keywords = item.get("keywords", [])
        if not isinstance(keywords, list) or any(
            not isinstance(keyword, str) or not keyword.strip() for keyword in keywords
        ):
            raise ValueError(f"{number}. özetin keywords alanı metinlerden oluşan bir liste olmalıdır.")
        summaries.append(BlogSummary(url, title, summary, tuple(keyword.strip() for keyword in keywords)))
        seen.add(url)
    return document, summaries
