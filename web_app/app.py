"""Optional Streamlit interface for the published blog chatbot."""

import sys
from pathlib import Path
import re
import unicodedata

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from infrastructure.adapters.llm.groq_service import GroqService
from local_blog_chat import (
    DEFAULT_GROQ_MODEL,
    PublishedPost,
    build_prompt,
    find_posts,
    format_excerpts,
    is_total_count_question,
    load_published_posts,
)


@st.cache_data(ttl=3600, show_spinner=False)
def published_posts() -> list[PublishedPost]:
    return load_published_posts()


def is_turkish_total_count_question(question: str) -> bool:
    text = unicodedata.normalize("NFKD", question.casefold().replace("ı", "i"))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return bool(re.fullmatch(
        r"\s*(?:(?:blogda|sitede|toplam)\s+)*(?:kac\s+yazi(?:miz)?\s+var(?:dir)?|"
        r"yazi\s+sayisi\s+kac(?:tir)?)\s*[?.!]*\s*",
        text,
    ))


def main() -> None:
    st.set_page_config(page_title="OpinionPickle Blog Sohbeti")
    st.title("OpinionPickle Blog Sohbeti")
    st.caption(
        "Yayımlanmış yazılarda anahtar kelimelerle arama yapın. Sorunuz ve seçilen "
        "alıntılar Groq'a gönderilir. Hassas bilgi girmeyin."
    )

    try:
        with st.spinner("Yayımlanmış yazılar yükleniyor..."):
            posts = published_posts()
    except (ValueError, RuntimeError) as exc:
        st.error("Yayımlanmış yazılar yüklenemedi. Lütfen daha sonra tekrar deneyin.")
        st.caption(f"Teknik ayrıntı: {exc}")
        return

    st.caption(
        f"{len(posts)} yayımlanmış yazı yüklendi. En fazla üç yazı gösterilir. "
        "Yazı adı ararken başlıktaki kelimeleri doğru yazın; benzer kelimeler eşleşmeyebilir."
    )
    with st.form("question_form"):
        question = st.text_input("Sorunuz", max_chars=1000)
        submitted = st.form_submit_button("Sor")

    if submitted:
        question = question.strip()
        st.session_state.result = None
        if not question:
            st.warning("Lütfen bir soru yazın.")
        elif is_total_count_question(question) or is_turkish_total_count_question(question):
            count = len(posts)
            st.session_state.result = {
                "answer": f"{count} yayımlanmış yazı yüklendi.",
                "posts": [],
            }
        else:
            matches = find_posts(question, posts)
            if matches:
                result = {
                    "answer": None,
                    "posts": matches,
                    "context": format_excerpts(matches, title_label="Başlık", text_label="Metin"),
                    "error": None,
                    "detail": None,
                }
                st.session_state.result = result
                try:
                    api_key = st.secrets["GROQ_API_KEY"]
                    model = st.secrets.get("GROQ_MODEL", DEFAULT_GROQ_MODEL)
                except (FileNotFoundError, KeyError):
                    result["error"] = "Groq yapılandırılmamış. Uygulama sahibi Streamlit sırlarında GROQ_API_KEY ayarlamalıdır."
                else:
                    if not isinstance(api_key, str) or not api_key.strip():
                        result["error"] = "Streamlit sırlarındaki GROQ_API_KEY boş olmayan bir metin olmalıdır."
                    elif not isinstance(model, str) or not model.strip():
                        result["error"] = "Streamlit sırlarındaki GROQ_MODEL boş olmayan bir metin olmalıdır."
                    else:
                        try:
                            service = GroqService(api_key, model)
                            with st.spinner("Yanıt hazırlanıyor..."):
                                result["answer"] = service.chat([{
                                    "role": "user",
                                    "content": build_prompt(question, result["context"]),
                                }])
                        except (ValueError, RuntimeError) as exc:
                            result["error"] = "Groq isteği başarısız oldu. Lütfen daha sonra tekrar deneyin."
                            result["detail"] = str(exc)
            else:
                st.warning(
                    "Eşleşen yazı bulunamadı. Yazı adı arıyorsanız başlıktaki kelimelerin "
                    "yazımını kontrol edin veya farklı anahtar kelimeler deneyin."
                )

    result = st.session_state.get("result")
    if result:
        if result.get("error"):
            st.error(result["error"])
            if result.get("detail"):
                st.caption(f"Teknik ayrıntı: {result['detail']}")
        if result.get("answer"):
            st.subheader("Yanıt")
            st.write(result["answer"])
        if result.get("answer") and result["posts"]:
            st.subheader("İlgili yazılar")
            for post in result["posts"]:
                st.link_button(post.title, post.url)
        if result.get("context"):
            with st.expander("Seçilen alıntılar"):
                st.text(result["context"])


if __name__ == "__main__":
    main()
