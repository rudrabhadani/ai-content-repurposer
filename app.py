"""Streamlit UI: paste an article or URL, get content for every channel."""
import json
import os
from pathlib import Path

import streamlit as st

try:                                   # Streamlit Cloud secrets -> env
    os.environ.setdefault("ANTHROPIC_API_KEY", st.secrets.get("ANTHROPIC_API_KEY", ""))
except Exception:
    pass

import llm
import repurpose

HERE = Path(__file__).parent
st.set_page_config(page_title="AI Content Repurposer", page_icon="♻️", layout="wide")

with st.sidebar:
    st.header("Settings")
    tone = st.selectbox("Tone", ["Professional", "Friendly", "Bold & punchy", "Educational"])
    audience = st.text_input("Audience", "Small business owners")
    threads = st.slider("Thread length", 3, 10, 5)
    if llm.available():
        st.success(f"AI mode · {llm.MODEL}")
    else:
        st.warning("Demo mode - picks key sentences with a word-frequency model. "
                   "Set ANTHROPIC_API_KEY for AI-written, channel-native posts.")

st.title("♻️ AI Content Repurposer")
st.caption("One article in → LinkedIn post, X/Twitter thread, newsletter blurb, Instagram caption and SEO tags out.")

src = st.radio("Source", ["Paste text", "From URL", "Sample article"], horizontal=True,
               index=2 if st.query_params.get("demo") == "1" else 0)
text = ""
if src == "Paste text":
    text = st.text_area("Article", height=220, placeholder="Paste your blog post or article…")
elif src == "From URL":
    url = st.text_input("Article URL", placeholder="https://…")
    if url:
        try:
            title, body = repurpose.fetch(url)
            text = f"# {title}\n\n{body}" if title else body
            st.caption(f"Fetched {len(text.split()):,} words")
        except Exception as e:                     # network / parsing problems
            st.error(f"Couldn't fetch that page: {e}")
else:
    text = (HERE / "sample_article.md").read_text()
    with st.expander("Sample article"):
        st.markdown(text)

go = st.button("Repurpose", type="primary", disabled=len(text.split()) < 80) or (
    st.query_params.get("demo") == "1" and "out" not in st.session_state)
if text and len(text.split()) < 80:
    st.caption("Add at least 80 words.")
if go and text:
    with st.spinner("Writing for every channel…"):
        try:
            st.session_state.out = repurpose.repurpose(text, tone, audience, threads)
        except llm.LLMError as e:
            st.error(str(e))

out = st.session_state.get("out")
if out:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("💼 LinkedIn")
        st.code(out["linkedin_post"] + ("\n\n" + " ".join(out["hashtags"]) if out["hashtags"] else ""),
                language=None, wrap_lines=True)
        st.subheader("📧 Newsletter")
        st.code(out["newsletter_blurb"], language=None, wrap_lines=True)
        st.subheader("📸 Instagram")
        st.code(out["instagram_caption"], language=None, wrap_lines=True)
    with c2:
        st.subheader(f"🧵 Thread ({len(out['x_thread'])} posts)")
        for post in out["x_thread"]:
            st.code(post, language=None, wrap_lines=True)
        st.subheader("🔎 SEO")
        st.write(f"**Title** ({len(out['seo_title'])} chars): {out['seo_title']}")
        st.write(f"**Meta description** ({len(out['meta_description'])} chars): {out['meta_description']}")
        st.subheader("✅ Key takeaways")
        for t in out["key_takeaways"]:
            st.write("• " + t)
    st.download_button("Download all (JSON)", json.dumps(out, indent=2, ensure_ascii=False),
                       "repurposed.json", width="stretch")
