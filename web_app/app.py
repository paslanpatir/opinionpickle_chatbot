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


@st.cache_resource(show_spinner=False)
def embedding_model():
    from sentence_transformers import SentenceTransformer
    from web_app.semantic_search import MODEL_ID, MODEL_REVISION

    return SentenceTransformer(MODEL_ID, revision=MODEL_REVISION, device="cpu", trust_remote_code=False)


@st.cache_data(ttl=3600, max_entries=2, show_spinner=False)
def semantic_index(posts: tuple[PublishedPost, ...], _model):
    from web_app.semantic_search import build_index

    return build_index(posts, _model)


def configured_groq() -> GroqService:
    try:
        api_key = st.secrets["GROQ_API_KEY"]
        model = st.secrets.get("GROQ_MODEL", DEFAULT_GROQ_MODEL)
    except (FileNotFoundError, KeyError) as exc:
        raise ValueError("Groq yapılandırılmamış. Uygulama sahibi Streamlit sırlarında GROQ_API_KEY ayarlamalıdır.") from exc
    if not isinstance(api_key, str) or not api_key.strip():
        raise ValueError("Streamlit sırlarındaki GROQ_API_KEY boş olmayan bir metin olmalıdır.")
    if not isinstance(model, str) or not model.strip():
        raise ValueError("Streamlit sırlarındaki GROQ_MODEL boş olmayan bir metin olmalıdır.")
    return GroqService(api_key, model)


def render_discovery(posts: list[PublishedPost], mode: str) -> None:
    try:
        from web_app.semantic_search import search_posts, similar_posts
    except ImportError as exc:
        st.error("Anlamsal arama bağımlılıkları yüklenemedi. Uygulama sahibi kurulumu kontrol etmelidir.")
        st.caption(f"Teknik ayrıntı: {exc}")
        return

    st.caption(
        "Anlamsal arama benzer anlamları bulmaya çalışır; sonuçlar yaklaşık önerilerdir. "
        "İlk kullanımda modelin yüklenmesi birkaç dakika sürebilir."
    )
    if mode == "Yazı bul":
        with st.form("semantic_search"):
            query = st.text_input("Ne hakkında okumak istersiniz?", max_chars=1000)
            submit = st.form_submit_button("Ara")
        if submit:
            if not query.strip():
                st.warning("Lütfen bir arama yazın.")
                return
            try:
                with st.spinner("Yazılar karşılaştırılıyor..."):
                    model = embedding_model()
                    index = semantic_index(tuple(posts), model)
                    matches = search_posts(query.strip(), index, model)
            except (OSError, RuntimeError, ValueError) as exc:
                st.error("Anlamsal arama kullanılamıyor. Lütfen daha sonra tekrar deneyin.")
                st.caption(f"Teknik ayrıntı: {exc}")
                return
            st.subheader("Önerilen yazılar")
            for post in matches:
                st.link_button(post.title, post.url)
        return

    selected = st.selectbox("Bir yazı seçin", posts, format_func=lambda post: post.title)
    if st.button("Benzer yazıları bul"):
        try:
            with st.spinner("Yazılar karşılaştırılıyor..."):
                model = embedding_model()
                index = semantic_index(tuple(posts), model)
                matches = similar_posts(selected, index)
        except (OSError, RuntimeError, ValueError) as exc:
            st.error("Benzer yazılar bulunamadı. Lütfen daha sonra tekrar deneyin.")
            st.caption(f"Teknik ayrıntı: {exc}")
            return
        st.session_state.similar_result = {"selected": selected, "matches": matches, "explanation": None}

    result = st.session_state.get("similar_result")
    if not result or result["selected"] != selected:
        return
    if not result["matches"]:
        st.info("Karşılaştırılacak başka yazı bulunamadı.")
        return
    st.subheader("Benzer yazılar")
    st.caption("Öneriler başlık ve yazıların anlamsal benzerliğine dayanır.")
    for post in result["matches"]:
        st.link_button(post.title, post.url)
    st.caption("Açıklama isterseniz seçilen yazının ve önerilerin ilk 1.000 karakteri Groq'a gönderilir.")
    if st.button("Benzerlikleri açıkla"):
        excerpts = [
            PublishedPost(post.title, post.url, post.text[:1000])
            for post in [selected, *result["matches"]]
        ]
        context = format_excerpts(excerpts, title_label="Başlık", text_label="Metin")
        try:
            service = configured_groq()
            with st.spinner("Açıklama hazırlanıyor..."):
                result["explanation"] = service.chat([{
                    "role": "user",
                    "content": build_prompt(
                        "İlk yazının diğer yazılarla benzerliklerini yalnızca verilen metinlere "
                        "dayanarak Türkçe açıkla. Emin olmadığın noktaları belirt.",
                        context,
                    ),
                }])
        except (ValueError, RuntimeError) as exc:
            st.error("Groq açıklaması alınamadı.")
            st.caption(f"Teknik ayrıntı: {exc}")
    if result["explanation"]:
        st.write(result["explanation"])


def normalize_count_question(question: str) -> str:
    text = unicodedata.normalize("NFKD", question.casefold().replace("ı", "i"))
    return "".join(char for char in text if not unicodedata.combining(char))


def is_turkish_total_count_question(question: str) -> bool:
    text = normalize_count_question(question)
    return bool(re.fullmatch(
        r"\s*(?:(?:blogda|sitede|toplam)\s+)*(?:kac\s+(?:tane\s+)?yazi(?:miz)?\s+var(?:dir)?|"
        r"yazi\s+sayisi\s+kac(?:tir)?)\s*[?.!]*\s*",
        text,
    ))


def is_topic_count_question(question: str) -> bool:
    text = normalize_count_question(question)
    turkish = re.search(r"\b(?:kac(?:tir)?|sayisi)\b", text) and re.search(
        r"\b(?:yazi|makale|gonderi|post)\w*\b", text
    )
    english = re.search(r"\bhow\s+many\b", text) and re.search(r"\b(?:posts?|articles?)\b", text)
    return bool(turkish or english)


def main() -> None:
    st.set_page_config(page_title="OpinionPickle Blog Sohbeti")
    st.title("OpinionPickle Blog Sohbeti")
    st.caption("Yayımlanmış yazıları keşfedin. Hassas bilgi girmeyin.")

    try:
        with st.spinner("Yayımlanmış yazılar yükleniyor..."):
            posts = published_posts()
    except (ValueError, RuntimeError) as exc:
        st.error("Yayımlanmış yazılar yüklenemedi. Lütfen daha sonra tekrar deneyin.")
        st.caption(f"Teknik ayrıntı: {exc}")
        return

    mode = st.radio("Bir seçenek belirleyin", ["Bloga sor", "Yazı bul", "Benzer yazılar"], horizontal=True)
    if mode != "Bloga sor":
        render_discovery(posts, mode)
        return

    st.caption(
        "Anahtar kelimelerle arama yapılır. Sorunuz ve seçilen alıntılar Groq'a gönderilir."
    )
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
        elif is_topic_count_question(question):
            st.session_state.result = {
                "answer": (
                    "Belirli bir konuyla ilgili toplam yazı sayısını güvenilir biçimde hesaplayamıyorum. "
                    "Bloga sor yalnızca seçilen en fazla üç yazıyı inceler. "
                    "İlgili yazıları keşfetmek için Yazı bul seçeneğini kullanabilirsiniz."
                ),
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
                    service = configured_groq()
                    with st.spinner("Yanıt hazırlanıyor..."):
                        result["answer"] = service.chat([{
                            "role": "user",
                            "content": (
                                build_prompt(question, result["context"])
                                + "\n\nThese excerpts are a limited selection, not the entire blog. "
                                "Do not infer a blog-wide topic count from them."
                            ),
                        }])
                except ValueError as exc:
                    result["error"] = str(exc)
                except RuntimeError as exc:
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
