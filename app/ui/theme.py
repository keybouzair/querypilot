from __future__ import annotations

import streamlit as st


def apply_theme() -> None:
    st.markdown(
        """
        <style>
        :root { --ink:#101827; --muted:#62718a; --line:#e8edf5; --blue:#4867ff; --cyan:#00b8d9; --mint:#12b981; }
        .stApp { background: radial-gradient(circle at 8% 0%, #edf2ff 0, transparent 28%), #f7f9fc; color:var(--ink); }
        [data-testid="stHeader"] { background:transparent; }
        .block-container { max-width:1260px; padding-top:2.4rem; padding-bottom:7rem; }
        [data-testid="stTabs"] button { font-size:.92rem; font-weight:650; padding:0.6rem 1.1rem; }
        [data-testid="stTabs"] [aria-selected="true"] { color:#3655ea; }
        .qp-hero { background:linear-gradient(120deg,#172348 0%,#2d4dc5 58%,#00a9c8 130%); border-radius:24px; padding:2.25rem 2.5rem; color:white; box-shadow:0 18px 42px rgba(48,76,180,.22); margin:0 0 1.5rem; overflow:hidden; position:relative; }
        .qp-hero:after { content:""; position:absolute; width:330px; height:330px; border:1px solid rgba(255,255,255,.18); border-radius:50%; right:-110px; top:-195px; box-shadow:0 0 0 42px rgba(255,255,255,.05),0 0 0 85px rgba(255,255,255,.04); }
        .qp-eyebrow { color:#b8e9ff; text-transform:uppercase; letter-spacing:.13em; font-size:.72rem; font-weight:700; margin-bottom:.7rem; }
        .qp-hero h1 { color:white; font-size:2.65rem; margin:0 0 .55rem; letter-spacing:-.045em; }
        .qp-hero p { margin:0; color:#dbe7ff; font-size:1.06rem; max-width:640px; line-height:1.55; }
        .qp-pill { display:inline-block; margin-top:1.2rem; padding:.35rem .72rem; border-radius:999px; background:rgba(255,255,255,.13); border:1px solid rgba(255,255,255,.18); color:#eef7ff; font-size:.78rem; }
        .section-label { font-weight:750; letter-spacing:-.02em; font-size:1.15rem; margin:1.1rem 0 .15rem; color:var(--ink); }
        .section-copy { color:var(--muted); margin-bottom:1rem; font-size:.92rem; }
        .qp-card { background:white; border:1px solid var(--line); border-radius:16px; padding:1.15rem 1.2rem; box-shadow:0 5px 16px rgba(22,35,65,.04); min-height:108px; }
        .qp-card-label { color:var(--muted); text-transform:uppercase; letter-spacing:.08em; font-size:.67rem; font-weight:750; }
        .qp-card-value { color:var(--ink); font-size:1.72rem; font-weight:780; letter-spacing:-.05em; margin-top:.4rem; }
        .qp-card-detail { color:#16936c; font-size:.78rem; margin-top:.2rem; }
        [data-testid="stChatInput"] { border:1px solid #cbd5e4; border-radius:16px; background:white; box-shadow:0 8px 25px rgba(36,53,91,.07); }
        [data-testid="stChatInput"] textarea { color:#ffffff !important; caret-color:#ffffff; font-size:1rem; }
        [data-testid="stChatInput"] textarea::placeholder { color:#b7c0d0 !important; opacity:1; }
        .stButton>button { width:100%; min-height:54px; text-align:left; border:1px solid #dce4f2; border-radius:13px; background:white; color:#26344c; font-weight:600; transition:all .18s ease; }
        .stButton>button:hover { border-color:#8ba0ff; color:#3655ea; transform:translateY(-1px); box-shadow:0 8px 20px rgba(62,89,220,.10); }
        [data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:14px; overflow:hidden; }
        .stAlert { border-radius:13px; }
        .qp-insight { background:linear-gradient(135deg,#effcf8,#f6fffd); border:1px solid #c9eee1; border-left:4px solid var(--mint); border-radius:14px; padding:1.15rem 1.25rem; margin:.3rem 0 1rem; }
        .qp-insight-title { color:#16775b; font-size:.74rem; font-weight:800; letter-spacing:.1em; text-transform:uppercase; margin-bottom:.35rem; }
        .qp-insight-copy { color:#1c3d36; line-height:1.55; }
        .qp-meta { color:var(--muted); font-size:.82rem; margin:.7rem 0; }
        .qp-guide { display:flex; gap:.75rem; margin:1.35rem 0 1.55rem; flex-wrap:wrap; }
        .qp-guide-item { flex:1 1 210px; background:rgba(255,255,255,.72); border:1px solid var(--line); border-radius:14px; padding:.95rem 1rem; }
        .qp-guide-number { color:#4563ef; font-weight:800; font-size:.72rem; letter-spacing:.08em; }
        .qp-guide-title { font-weight:750; font-size:.94rem; margin:.2rem 0; color:var(--ink); }
        .qp-guide-copy { color:var(--muted); font-size:.8rem; line-height:1.4; }
        .qp-example-tag { display:inline-block; color:#4965dd; background:#edf1ff; border-radius:999px; padding:.22rem .55rem; font-size:.68rem; font-weight:750; margin:0 0 .35rem; }
        [data-testid="stExpander"] { border:1px solid var(--line); border-radius:12px; background:white; }
        @media (max-width: 700px) { .block-container { padding:1rem 1rem 6rem; } .qp-hero { padding:1.7rem; } .qp-hero h1 { font-size:2rem; } }
        </style>
        """,
        unsafe_allow_html=True,
    )


def metric_card(label: str, value: str, detail: str) -> None:
    st.markdown(
        f'<div class="qp-card"><div class="qp-card-label">{label}</div><div class="qp-card-value">{value}</div><div class="qp-card-detail">{detail}</div></div>',
        unsafe_allow_html=True,
    )


def example_label(category: str, question: str) -> None:
    st.markdown(f'<div class="qp-example-tag">{category}</div>', unsafe_allow_html=True)
