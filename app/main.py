from __future__ import annotations
import sys
from pathlib import Path
from dotenv import load_dotenv

# `streamlit run app/main.py` executes this file as a script, so add the
# repository root before importing the application package.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv(PROJECT_ROOT / ".env")

import pandas as pd
import streamlit as st
from app.agent.graph import run_question
from app.db.connection import ensure_local_database
from app.logging.query_log import recent_runs, run_metrics
from app.ui.theme import apply_theme, example_label, metric_card
from app.viz.chart_selector import render_chart

st.set_page_config(page_title="QueryPilot", page_icon="✈️", layout="wide")
apply_theme()
with st.spinner("Preparing the synthetic payments dataset (first run only)…"):
    seeded = ensure_local_database()
analyst, admin = st.tabs(["Analyst", "Admin metrics"])
with analyst:
    st.markdown("""
    <section class="qp-hero">
      <div class="qp-eyebrow">AI · SQL · Business intelligence</div>
      <h1>QueryPilot</h1>
      <p>Ask a business question in plain English. Get safe SQL, an evidence-backed answer, and a decision-ready chart in seconds.</p>
      <span class="qp-pill">● Guarded read-only analytics</span>
    </section>
    """, unsafe_allow_html=True)
    if seeded:
        st.success("Dataset ready — 200,000 synthetic transactions are available to analyse.")
    st.markdown('''
    <div class="section-label">What would you like to understand?</div>
    <div class="section-copy">Use an example below or ask about revenue, customers, merchants, refunds, or payment performance.</div>
    <div class="qp-guide">
      <div class="qp-guide-item"><div class="qp-guide-number">01 · ASK</div><div class="qp-guide-title">Use plain English</div><div class="qp-guide-copy">No SQL knowledge needed—describe the business decision you need to make.</div></div>
      <div class="qp-guide-item"><div class="qp-guide-number">02 · VERIFY</div><div class="qp-guide-title">We guard every query</div><div class="qp-guide-copy">Only validated, read-only SQL runs against the payments database.</div></div>
      <div class="qp-guide-item"><div class="qp-guide-number">03 · DECIDE</div><div class="qp-guide-title">Read the evidence</div><div class="qp-guide-copy">Review the table, chart, insight, and generated SQL in one place.</div></div>
    </div>
    ''', unsafe_allow_html=True)
    examples = [
        ("Revenue", "Which zone has the highest revenue?"),
        ("Merchants", "Top 10 merchants by successful transaction value"),
        ("Reliability", "What is the UPI failure rate by month?"),
        ("Trends", "Show monthly successful revenue"),
        ("Customers", "Revenue by customer segment"),
        ("Refunds", "Which merchant categories have the highest refund rate?"),
        ("Payments", "Compare successful revenue by payment method"),
        ("Geography", "Show revenue by state"),
    ]
    question = st.chat_input("Ask a business question")
    st.markdown('<div class="section-label">Try an analyst prompt</div><div class="section-copy">Choose a ready-made question to explore the dataset.</div>', unsafe_allow_html=True)
    for row_start in range(0, len(examples), 4):
        cols = st.columns(4)
        for col, (category, example) in zip(cols, examples[row_start:row_start + 4]):
            with col:
                example_label(category, example)
                if st.button(example, key=f"example_{row_start}_{category}"):
                    question = example
    if question:
        with st.spinner("Inspecting schema, validating SQL, and analyzing results…"):
            result = run_question(question)
        if result.get("clarification"):
            st.info(result["clarification"])
        elif result.get("error") or result.get("execution_error") or result.get("validation_error"):
            st.error(result.get("error") or result.get("execution_error") or result.get("validation_error"))
        else:
            st.markdown(f'<div class="qp-insight"><div class="qp-insight-title">Analyst insight</div><div class="qp-insight-copy">{result["insight"]}</div></div>', unsafe_allow_html=True)
            st.markdown('<div class="section-label">Evidence</div><div class="section-copy">The complete result set and chart below are generated from the validated query.</div>', unsafe_allow_html=True)
            st.dataframe(pd.DataFrame(result["rows"]), use_container_width=True)
            chart = result["chart"]
            if chart["type"] == "metric": st.metric(chart["y"], result["rows"][0][chart["y"]])
            else: st.plotly_chart(render_chart(result["rows"], chart), use_container_width=True)
            with st.expander("Validated SQL"): st.code(result["sql"], language="sql")
            st.markdown(f"<div class='qp-meta'>✓ {len(result['rows'])} rows returned &nbsp;·&nbsp; {result.get('latency_ms', 0)} ms &nbsp;·&nbsp; {result.get('retries', 0)} repair attempts</div>", unsafe_allow_html=True)

with admin:
    st.markdown("<div class='section-label' style='font-size:2rem'>Operations overview</div><div class='section-copy'>Live reliability signals for every guarded analyst request.</div>", unsafe_allow_html=True)
    records = recent_runs()
    metrics = run_metrics(records)
    metric_cols = st.columns(4)
    with metric_cols[0]: metric_card("Total runs", str(metrics["runs"]), "All logged requests")
    with metric_cols[1]: metric_card("Success rate", f"{metrics['success_rate']:.1f}%", "Validated completions")
    with metric_cols[2]: metric_card("Average latency", f"{metrics['avg_latency_ms']:.0f} ms", "End-to-end execution")
    with metric_cols[3]: metric_card("Average retries", f"{metrics['avg_retries']:.2f}", "Self-correction rate")
    if records:
        st.markdown('<div class="section-label">Recent query history</div><div class="section-copy">A transparent audit trail of recent agent activity.</div>', unsafe_allow_html=True)
        st.dataframe(pd.DataFrame(records)[["timestamp", "question", "row_count", "latency_ms", "retries", "success"]], use_container_width=True)
    else:
        st.info("No runs have been logged yet.")
