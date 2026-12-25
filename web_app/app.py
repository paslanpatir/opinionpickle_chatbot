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


def cancel_preview() -> None:
    st.session_state.pending = None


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
        "alıntılar yalnızca onayınızdan sonra Groq'a gönderilir. Hassas bilgi girmeyin."
    )

    try:
        with st.spinner("Yayımlanmış yazılar yükleniyor..."):
            posts = published_posts()
    except (ValueError, RuntimeError) as exc:
        st.error("Yayımlanmış yazılar yüklenemedi. Lütfen daha sonra tekrar deneyin.")
        st.caption(f"Teknik ayrıntı: {exc}")
        return

    st.caption(f"{len(posts)} yayımlanmış yazı yüklendi. En fazla üç yazı gösterilir.")
    with st.form("question_form"):
        question = st.text_input("Sorunuz", max_chars=1000)
        submitted = st.form_submit_button("Yazıları bul")

    if submitted:
        question = question.strip()
        st.session_state.pending = None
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
                st.session_state.pending = {
                    "question": question,
                    "posts": matches,
                    "context": format_excerpts(matches, title_label="Başlık", text_label="Metin"),
                }
            else:
                st.warning("Eşleşen yazı bulunamadı. Farklı anahtar kelimeler deneyin.")

    pending = st.session_state.get("pending")
    if pending:
        st.subheader("Göndermeden önce inceleyin")
        st.text(pending["context"])
        if st.button("Soruyu ve alıntıları Groq'a gönder"):
            try:
                api_key = st.secrets["GROQ_API_KEY"]
                model = st.secrets.get("GROQ_MODEL", DEFAULT_GROQ_MODEL)
            except (FileNotFoundError, KeyError):
                st.error("Groq yapılandırılmamış. Uygulama sahibi Streamlit sırlarında GROQ_API_KEY ayarlamalıdır.")
            else:
                if not isinstance(api_key, str) or not api_key.strip():
                    st.error("Streamlit sırlarındaki GROQ_API_KEY boş olmayan bir metin olmalıdır.")
                elif not isinstance(model, str) or not model.strip():
                    st.error("Streamlit sırlarındaki GROQ_MODEL boş olmayan bir metin olmalıdır.")
                else:
                    try:
                        service = GroqService(api_key, model)
                        answer = service.chat([{
                            "role": "user",
                            "content": build_prompt(pending["question"], pending["context"]),
                        }])
                    except (ValueError, RuntimeError) as exc:
                        st.error("Groq isteği başarısız oldu. Lütfen daha sonra tekrar deneyin.")
                        st.caption(f"Teknik ayrıntı: {exc}")
                    else:
                        st.session_state.result = {"answer": answer, "posts": pending["posts"]}
                        st.session_state.pending = None
                        st.rerun()
        st.button("İptal", on_click=cancel_preview)

    result = st.session_state.get("result")
    if result:
        st.subheader("Yanıt")
        st.write(result["answer"])
        if result["posts"]:
            st.subheader("İlgili yazılar")
            for post in result["posts"]:
                st.link_button(post.title, post.url)


if __name__ == "__main__":
    main()
