"""Optional Streamlit interface for the published blog chatbot."""

import sys
from pathlib import Path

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


def main() -> None:
    st.set_page_config(page_title="OpinionPickle Blog Chat")
    st.title("OpinionPickle Blog Chat")
    st.caption(
        "Search published posts by keyword. Your question and selected excerpts "
        "are sent to Groq only after you approve them. Do not enter sensitive information."
    )

    try:
        with st.spinner("Loading published posts..."):
            posts = published_posts()
    except (ValueError, RuntimeError) as exc:
        st.error(f"Could not load published posts: {exc}")
        return

    st.caption(f"{len(posts)} published posts loaded. Search results are limited to three posts.")
    with st.form("question_form"):
        question = st.text_input("Your question", max_chars=1000)
        submitted = st.form_submit_button("Find posts")

    if submitted:
        question = question.strip()
        st.session_state.pending = None
        st.session_state.result = None
        if not question:
            st.warning("Enter a question.")
        elif is_total_count_question(question):
            count = len(posts)
            st.session_state.result = {
                "answer": f"There {'is' if count == 1 else 'are'} {count} published post{'s' if count != 1 else ''} loaded.",
                "posts": [],
            }
        else:
            matches = find_posts(question, posts)
            if matches:
                st.session_state.pending = {
                    "question": question,
                    "posts": matches,
                    "context": format_excerpts(matches),
                }
            else:
                st.warning("No matching published posts were found. Try different keywords.")

    pending = st.session_state.get("pending")
    if pending:
        st.subheader("Review before sending")
        st.text(pending["context"])
        if st.button("Send question and excerpts to Groq"):
            try:
                api_key = st.secrets["GROQ_API_KEY"]
                model = st.secrets.get("GROQ_MODEL", DEFAULT_GROQ_MODEL)
            except (FileNotFoundError, KeyError):
                st.error("Groq is not configured. The app owner must set GROQ_API_KEY in Streamlit secrets.")
            else:
                if not isinstance(api_key, str) or not api_key.strip():
                    st.error("GROQ_API_KEY must be a non-empty string in Streamlit secrets.")
                elif not isinstance(model, str) or not model.strip():
                    st.error("GROQ_MODEL must be a non-empty string in Streamlit secrets.")
                else:
                    try:
                        service = GroqService(api_key, model)
                        answer = service.chat([{
                            "role": "user",
                            "content": build_prompt(pending["question"], pending["context"]),
                        }])
                    except (ValueError, RuntimeError) as exc:
                        st.error(f"Groq error: {exc}")
                    else:
                        st.session_state.result = {"answer": answer, "posts": pending["posts"]}
                        st.session_state.pending = None
                        st.rerun()
        st.button("Cancel", on_click=cancel_preview)

    result = st.session_state.get("result")
    if result:
        st.subheader("Answer")
        st.write(result["answer"])
        if result["posts"]:
            st.subheader("Related published posts")
            for post in result["posts"]:
                st.link_button(post.title, post.url)


if __name__ == "__main__":
    main()
