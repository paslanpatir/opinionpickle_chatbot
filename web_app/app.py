"""Optional Streamlit interface for the published blog chatbot."""

import sys
from pathlib import Path
import re
from typing import Literal
import unicodedata

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from infrastructure.adapters.llm.gemini_service import GeminiService
from infrastructure.adapters.llm.groq_service import GroqService
from local_blog_chat import (
    DEFAULT_GROQ_MODEL,
    PublishedPost,
    build_prompt,
    format_excerpts,
    is_total_count_question,
    load_published_posts,
)
from ports.llm.llm_service_port import LLMServicePort

Provider = Literal["gemini", "groq"]
DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"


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


def selected_provider() -> Provider:
    try:
        value = st.secrets.get("LLM_PROVIDER", "gemini")
    except FileNotFoundError:
        return "gemini"
    if isinstance(value, str):
        value = value.strip().lower()
        if value == "gemini":
            return "gemini"
        if value == "groq":
            return "groq"
    raise ValueError("LLM_PROVIDER değeri 'gemini' veya 'groq' olmalıdır.")


def provider_label(provider: Provider) -> str:
    return "Google Gemini" if provider == "gemini" else "Groq"


def configured_service(provider: Provider) -> LLMServicePort:
    key_setting = f"{provider.upper()}_API_KEY"
    model_setting = f"{provider.upper()}_MODEL"
    default_model = DEFAULT_GEMINI_MODEL if provider == "gemini" else DEFAULT_GROQ_MODEL
    try:
        api_key = st.secrets[key_setting]
        model = st.secrets.get(model_setting, default_model)
    except (FileNotFoundError, KeyError) as exc:
        raise ValueError(
            f"{provider_label(provider)} yapılandırılmamış. "
            f"Uygulama sahibi Streamlit sırlarında {key_setting} ayarlamalıdır."
        ) from exc
    if not isinstance(api_key, str) or not api_key.strip():
        raise ValueError(f"Streamlit sırlarındaki {key_setting} boş olmayan bir metin olmalıdır.")
    if not isinstance(model, str) or not model.strip():
        raise ValueError(f"Streamlit sırlarındaki {model_setting} boş olmayan bir metin olmalıdır.")
    model = model.strip()
    if provider == "gemini":
        thinking_level = "LOW" if model == DEFAULT_GEMINI_MODEL else None
        return GeminiService(api_key.strip(), model, max_output_tokens=8192, thinking_level=thinking_level)
    return GroqService(api_key.strip(), model)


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
    try:
        provider = selected_provider()
    except ValueError as exc:
        st.error(str(exc))
        return
    label = provider_label(provider)
    st.caption(
        "Açıklama isterseniz seçilen yazının ve önerilerin ilk 1.000 karakteri "
        f"şu sağlayıcıya gönderilir: {label}."
    )
    if st.button("Benzerlikleri açıkla"):
        excerpts = [
            PublishedPost(post.title, post.url, post.text[:1000])
            for post in [selected, *result["matches"]]
        ]
        context = format_excerpts(excerpts, title_label="Başlık", text_label="Metin")
        try:
            service = configured_service(provider)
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
            st.error(f"{label} açıklaması alınamadı.")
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


def render_summary_questions(posts: list[PublishedPost]) -> None:
    from web_app.blog_summaries import load_summaries

    try:
        document, summaries = load_summaries()
    except ValueError as exc:
        st.error("Yazı özetleri kullanılamıyor.")
        st.caption(f"Teknik ayrıntı: {exc}")
        return

    posts_by_url = {post.url: post for post in posts}
    unmatched = sum(summary.url not in posts_by_url for summary in summaries)
    if unmatched:
        st.warning(
            f"{unmatched} özet yayımlanmış bir yazıyla eşleşmedi; yine de sağlayıcıya gönderilecek. "
            "URL'leri kontrol edin."
        )

    try:
        provider = selected_provider()
    except ValueError as exc:
        st.error(str(exc))
        return
    st.caption(
        "Sorunuz, özet dosyasının tamamı ve ilgili olabilecek yazı alıntıları "
        f"şu sağlayıcıya gönderilir: {provider_label(provider)}."
    )
    st.caption(f"{len(summaries)} yazının özeti gönderilir. Ayrıca en fazla beş yazıdan alıntı seçilir.")
    with st.form("summary_question_form"):
        question = st.text_input("Sorunuz", max_chars=1000)
        submitted = st.form_submit_button("Özetlerde ara")

    if submitted:
        st.session_state.summary_result = None
        question = question.strip()
        if not question:
            st.warning("Lütfen bir soru yazın.")
            return
        try:
            service = configured_service(provider)
            from web_app.semantic_search import search_excerpts

            with st.spinner("İlgili yazılar aranıyor..."):
                model = embedding_model()
                original_index = semantic_index(tuple(posts), model)
                sources = search_excerpts(question, original_index, model)
            context = (
                "Özet dosyasının tamamı (JSON):\n"
                + document
                + "\n\nYaklaşık aramayla seçilen yazı alıntıları:\n"
                + format_excerpts(sources, title_label="Başlık", text_label="Alıntı")
            )
            result = {"answer": None, "posts": sources, "context": context, "error": None, "detail": None}
            st.session_state.summary_result = result
            with st.spinner("Yanıt hazırlanıyor..."):
                result["answer"] = service.chat([{
                    "role": "user",
                    "content": (
                        build_prompt(question, context)
                        + "\n\nThe summary file may be incomplete or outdated. The excerpts are approximate "
                        "search results and may be unrelated. Do not infer a blog-wide topic count from them."
                    ),
                }])
        except (ImportError, OSError, RuntimeError, ValueError, TimeoutError) as exc:
            result = st.session_state.get("summary_result")
            if result is None:
                st.error("Özet araması veya sağlayıcı kullanılamıyor.")
                st.caption(f"Teknik ayrıntı: {exc}")
                return
            result["error"] = f"{provider_label(provider)} isteği başarısız oldu. Lütfen daha sonra tekrar deneyin."
            result["detail"] = str(exc) or type(exc).__name__

    result = st.session_state.get("summary_result")
    if result:
        if result["error"]:
            st.error(result["error"])
            st.caption(f"Teknik ayrıntı: {result['detail']}")
        if result["answer"]:
            st.subheader("Yanıt")
            st.write(result["answer"])
        st.subheader("Seçilen yazılar")
        st.caption("Alıntılar yaklaşık eşleşmelerdir; ilgili olmayabilir.")
        for post in result["posts"]:
            st.link_button(post.title, post.url)
        with st.expander("Tüm özetler ve seçilen alıntılar"):
            st.text(result["context"])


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

    mode = st.radio(
        "Bir seçenek belirleyin",
        ["Bloga sor", "Yazı bul", "Benzer yazılar", "Özetlerle bloga sor"],
        horizontal=True,
    )
    if mode == "Özetlerle bloga sor":
        render_summary_questions(posts)
        return
    if mode != "Bloga sor":
        render_discovery(posts, mode)
        return

    try:
        provider = selected_provider()
    except ValueError as exc:
        provider = None
        st.error(str(exc))
    if provider is not None:
        st.caption(
            "Anlamsal arama yaklaşık sonuçlar sunar. Sorunuz ve seçilen alıntılar "
            f"şu sağlayıcıya gönderilir: {provider_label(provider)}."
        )
    st.caption(
        f"{len(posts)} yayımlanmış yazı yüklendi. En fazla beş yazı seçilir. "
        "İlk aramada modelin yüklenmesi birkaç dakika sürebilir."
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
                    "Bloga sor yalnızca seçilen en fazla beş yazının alıntılarını inceler. "
                    "İlgili yazıları keşfetmek için Yazı bul seçeneğini kullanabilirsiniz."
                ),
                "posts": [],
            }
        elif provider is not None:
            try:
                service = configured_service(provider)
            except ValueError as exc:
                st.error(str(exc))
            else:
                try:
                    from web_app.semantic_search import search_excerpts

                    with st.spinner("İlgili yazılar aranıyor..."):
                        model = embedding_model()
                        index = semantic_index(tuple(posts), model)
                        matches = search_excerpts(question, index, model)
                except (ImportError, OSError, RuntimeError, ValueError) as exc:
                    st.error("Anlamsal arama kullanılamıyor. Lütfen daha sonra tekrar deneyin.")
                    st.caption(f"Teknik ayrıntı: {exc}")
                    return
                result = {
                    "answer": None,
                    "posts": matches,
                    "context": format_excerpts(matches, title_label="Başlık", text_label="Metin"),
                    "error": None,
                    "detail": None,
                }
                st.session_state.result = result
                try:
                    with st.spinner("Yanıt hazırlanıyor..."):
                        result["answer"] = service.chat([{
                            "role": "user",
                            "content": (
                                build_prompt(question, result["context"])
                                + "\n\nThese excerpts are approximate search results, not the entire blog. "
                                "Some may be unrelated to the question. If the excerpts do not provide "
                                "an answer, say so. Do not infer a blog-wide topic count from them."
                            ),
                        }])
                except ValueError as exc:
                    result["error"] = str(exc)
                except RuntimeError as exc:
                    result["error"] = f"{provider_label(provider)} isteği başarısız oldu. Lütfen daha sonra tekrar deneyin."
                    result["detail"] = str(exc)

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
            st.subheader("Önerilen yazılar")
            st.caption("Bunlar yaklaşık arama sonuçlarıdır; her yazı sorunuzla ilgili olmayabilir.")
            for post in result["posts"]:
                st.link_button(post.title, post.url)
        if result.get("context"):
            with st.expander("Seçilen alıntılar"):
                st.text(result["context"])


if __name__ == "__main__":
    main()
