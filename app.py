"""app.py - Streamlit web UI, styled to match the Lead Petroleum brand.

    streamlit run ui/app.py

Brand guidelines extracted from leadpetroleum.com:
    Palette      - Black (#0a0a0a), Dark navy (#1a1a2e), Gold (#a39800)
    Fonts        - Poppins (headings), Roboto (body)
    Voice        - Professional, corporate, concise
    Accent use   - Gold for CTAs, links, and emphasis
"""
from __future__ import annotations

import sys
from pathlib import Path

# Allow running from project root
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st

from api.rag import (
    RAGEngine,
    CATALOGUE_URL,
    COMPANY_PHONE,
    COMPANY_EMAIL_GENERAL,
)


# Brand palette
BRAND_BLACK = "#0a0a0a"
BRAND_NAVY = "#1a1a2e"
BRAND_GOLD = "#a39800"
BRAND_GOLD_BRIGHT = "#d4b52e"
BRAND_GRAY_LIGHT = "#f5f5f5"
BRAND_GRAY_TEXT = "#333333"


st.set_page_config(
    page_title="Lead Petroleum AI Assistant",
    page_icon="⛽",
    layout="wide",
    initial_sidebar_state="expanded",
)


# One-time engine init
@st.cache_resource
def get_engine() -> RAGEngine:
    return RAGEngine()


# Brand styling - CSS injection
st.markdown(
    f"""
    <style>
    /* Load Poppins and Roboto from Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700&family=Roboto:wght@400;500;700&display=swap');

    /* Global font family */
    html, body, [class*="css"] {{
        font-family: 'Roboto', sans-serif !important;
    }}

    /* Headings in Poppins, matching lead petroleum website */
    h1, h2, h3, h4, h5, h6 {{
        font-family: 'Poppins', sans-serif !important;
        font-weight: 600 !important;
    }}

    /* Main page background */
    .stApp {{
        background-color: {BRAND_GRAY_LIGHT};
    }}

    /* Sidebar - dark theme to match site header */
    [data-testid="stSidebar"] {{
        background: linear-gradient(180deg, {BRAND_BLACK} 0%, {BRAND_NAVY} 100%);
    }}

    [data-testid="stSidebar"] * {{
        color: #e8e8e8 !important;
    }}

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] h4 {{
        color: {BRAND_GOLD_BRIGHT} !important;
    }}

    /* Sidebar buttons - gold accent on hover */
    [data-testid="stSidebar"] .stButton button {{
        background-color: transparent;
        border: 1px solid rgba(163, 152, 0, 0.4);
        color: #e8e8e8 !important;
        text-align: left;
        justify-content: flex-start;
        font-size: 13px;
        padding: 8px 12px;
        transition: all 0.2s ease;
    }}

    [data-testid="stSidebar"] .stButton button:hover {{
        background-color: {BRAND_GOLD};
        border-color: {BRAND_GOLD};
        color: {BRAND_BLACK} !important;
    }}

    /* Chat message bubbles */
    [data-testid="stChatMessage"] {{
        background-color: white;
        border-radius: 8px;
        padding: 12px 16px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
        margin-bottom: 8px;
    }}

    /* User message - slight gold left border to indicate speaker */
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {{
        border-left: 3px solid {BRAND_GOLD};
    }}

    /* Assistant message - navy left border */
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) {{
        border-left: 3px solid {BRAND_NAVY};
    }}

    /* Chat input - gold accent on focus */
    [data-testid="stChatInput"] textarea:focus {{
        border-color: {BRAND_GOLD} !important;
        box-shadow: 0 0 0 1px {BRAND_GOLD} !important;
    }}

    /* Links in chat responses */
    [data-testid="stChatMessage"] a {{
        color: {BRAND_GOLD} !important;
        text-decoration: underline;
        text-decoration-color: rgba(163, 152, 0, 0.4);
    }}

    [data-testid="stChatMessage"] a:hover {{
        color: {BRAND_GOLD_BRIGHT} !important;
    }}

    /* Hide Streamlit default elements we don't need */
    #MainMenu {{visibility: hidden;}}
    footer {{visibility: hidden;}}
    header {{visibility: hidden;}}

    /* Custom header */
    .brand-header {{
        background: linear-gradient(135deg, {BRAND_BLACK} 0%, {BRAND_NAVY} 100%);
        color: white;
        padding: 24px 32px;
        border-radius: 8px;
        margin-bottom: 24px;
        border-left: 4px solid {BRAND_GOLD};
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }}

    .brand-header h1 {{
        color: {BRAND_GOLD_BRIGHT} !important;
        font-family: 'Poppins', sans-serif !important;
        font-size: 24px !important;
        font-weight: 700 !important;
        margin: 0 !important;
        letter-spacing: 0.5px;
    }}

    .brand-header .tagline {{
        color: #c8c8c8;
        font-size: 14px;
        margin-top: 6px;
        font-family: 'Roboto', sans-serif;
    }}

    .brand-header .assistant-badge {{
        display: inline-block;
        background: {BRAND_GOLD};
        color: {BRAND_BLACK};
        font-size: 11px;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 3px;
        margin-left: 12px;
        vertical-align: middle;
        letter-spacing: 0.5px;
        text-transform: uppercase;
        font-family: 'Poppins', sans-serif;
    }}

    /* Category pills in sidebar */
    .cat-pill {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 8px 12px;
        margin-bottom: 4px;
        background: rgba(255,255,255,0.04);
        border-radius: 4px;
        border-left: 2px solid transparent;
        transition: all 0.2s ease;
        font-size: 13px;
    }}

    .cat-pill:hover {{
        background: rgba(163, 152, 0, 0.1);
        border-left-color: {BRAND_GOLD};
    }}

    .cat-pill .count {{
        background: rgba(163, 152, 0, 0.2);
        color: {BRAND_GOLD_BRIGHT};
        font-size: 11px;
        font-weight: 600;
        padding: 1px 6px;
        border-radius: 10px;
        min-width: 22px;
        text-align: center;
    }}

    /* Section divider in sidebar */
    .sidebar-section-title {{
        color: {BRAND_GOLD_BRIGHT} !important;
        font-family: 'Poppins', sans-serif !important;
        font-size: 12px !important;
        font-weight: 600 !important;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin: 24px 0 12px 0;
        padding-bottom: 8px;
        border-bottom: 1px solid rgba(163, 152, 0, 0.25);
    }}

    /* Footer contact strip */
    .contact-strip {{
        background: white;
        padding: 12px 20px;
        border-radius: 6px;
        border-top: 2px solid {BRAND_GOLD};
        margin-top: 24px;
        font-size: 12px;
        color: {BRAND_GRAY_TEXT};
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px;
    }}

    .contact-strip a {{
        color: {BRAND_GOLD} !important;
        text-decoration: none;
        font-weight: 500;
    }}

    .contact-strip a:hover {{
        text-decoration: underline;
    }}

    </style>
    """,
    unsafe_allow_html=True,
)


# Branded header
st.markdown(
    """
    <div class="brand-header">
      <h1>⛽ LEAD PETROLEUM <span class="assistant-badge">AI Assistant</span></h1>
      <div class="tagline">Ask about any lubricant product, specification, or get a tailored recommendation.</div>
    </div>
    """,
    unsafe_allow_html=True,
)


# Sidebar - category navigation + examples
with st.sidebar:
    # Small logo area (text-based since we don't bundle the actual logo image)
    st.markdown(
        f"""
        <div style='padding:8px 0 16px 0;border-bottom:1px solid rgba(163,152,0,0.25);margin-bottom:12px'>
          <div style='font-family:Poppins,sans-serif;font-weight:700;font-size:18px;color:{BRAND_GOLD_BRIGHT};letter-spacing:1px'>LEAD PETROLEUM</div>
          <div style='font-family:Roboto,sans-serif;font-size:10px;color:#a8a8a8;letter-spacing:2px;margin-top:2px'>LUBRICANTS · GREASE · SPECIALTY</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    engine = get_engine()
    products = engine.retriever.all_products()
    by_cat: dict[str, int] = {}
    for p in products:
        by_cat[p["category"]] = by_cat.get(p["category"], 0) + 1

    # Product categories - visually polished
    st.markdown(
        '<div class="sidebar-section-title">Product Categories</div>',
        unsafe_allow_html=True,
    )
    for cat, n in sorted(by_cat.items(), key=lambda x: -x[1]):
        st.markdown(
            f"""
            <div class="cat-pill">
              <span>{cat}</span>
              <span class="count">{n}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Example questions
    st.markdown(
        '<div class="sidebar-section-title">Try asking</div>',
        unsafe_allow_html=True,
    )
    examples = [
        "What oil for my diesel truck with API CK-4?",
        "Best oil for a Toyota Corolla 2018",
        "Compare MEGA 7000 and GIGA 10000",
        "Oil for my Honda CBR 150cc motorcycle",
        "Tell me about LEAD YOTTA 15000",
        "How can I contact you?",
    ]
    for ex in examples:
        if st.button(ex, key=f"ex_{ex}", use_container_width=True):
            st.session_state.pending_query = ex


# Chat state
if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_query" in st.session_state:
    pending = st.session_state.pending_query
    del st.session_state.pending_query
    st.session_state.messages.append({"role": "user", "content": pending})
    st.session_state.auto_answer = pending


# Render history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])


# Welcome message when chat is empty
if not st.session_state.messages:
    st.markdown(
        f"""
        <div style='text-align:center;padding:48px 24px;color:{BRAND_GRAY_TEXT}'>
          <div style='font-size:48px;margin-bottom:8px'>⛽</div>
          <div style='font-family:Poppins,sans-serif;font-weight:600;font-size:20px;color:{BRAND_NAVY};margin-bottom:8px'>
            Welcome to the Lead Petroleum AI Assistant
          </div>
          <div style='font-family:Roboto,sans-serif;font-size:14px;max-width:520px;margin:0 auto;line-height:1.5'>
            Start by asking about a product, or describe your vehicle and application for a tailored recommendation.
            Click one of the example questions on the left to get started.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# Answer the pending query
def answer(query: str) -> None:
    with st.chat_message("assistant"):
        placeholder = st.empty()
        text = ""
        try:
            for token in engine.stream(query):
                text += token
                placeholder.markdown(text + "▌")
            placeholder.markdown(text)
            st.session_state.messages.append({"role": "assistant", "content": text})
        except Exception as e:
            err = (
                f"⚠️ **Unable to reach the AI service.**\n\n"
                f"`{e}`\n\n"
                f"Please check that Ollama is running. If the issue persists, "
                f"contact [{COMPANY_EMAIL_GENERAL}](mailto:{COMPANY_EMAIL_GENERAL}) "
                f"or call {COMPANY_PHONE}."
            )
            placeholder.markdown(err)
            st.session_state.messages.append({"role": "assistant", "content": err})


if "auto_answer" in st.session_state:
    q = st.session_state.auto_answer
    del st.session_state.auto_answer
    answer(q)


query = st.chat_input("Ask about a product, spec, or recommendation...")
if query:
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.markdown(query)
    answer(query)


# Contact strip at bottom
st.markdown(
    f"""
    <div class="contact-strip">
      <div>
        <strong>LEAD PETROLEUM</strong> · Ajman, UAE
      </div>
      <div>
        📞 <a href="tel:+971555757330">{COMPANY_PHONE}</a>
        &nbsp;·&nbsp;
        ✉️ <a href="mailto:{COMPANY_EMAIL_GENERAL}">{COMPANY_EMAIL_GENERAL}</a>
        &nbsp;·&nbsp;
        📄 <a href="{CATALOGUE_URL}" target="_blank">Full Catalogue PDF</a>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)
