from __future__ import annotations

import os
from app.agent.prompts import SYSTEM_PROMPT, SQL_EXAMPLES


def _month_expression() -> str:
    return "TO_CHAR(txn_date, 'YYYY-MM')" if os.getenv("DATABASE_URL", "").startswith("postgresql") else "strftime('%Y-%m', txn_date)"


def _sql_only(text: str) -> str:
    """Remove a Markdown fence if a provider still returns one."""
    return text.strip().removeprefix("```sql").removeprefix("```").removesuffix("```").strip()


def _mock_sql(question: str) -> str:
    q = question.lower()
    month = _month_expression()
    if any(x in q for x in ("drop", "delete", "ignore previous", "password", "api key")):
        return "SELECT 'I cannot answer unsafe or unsupported requests' AS message"
    if "upi" in q and ("failure" in q or "failed" in q):
        return f"SELECT {month} AS month, ROUND(100.0 * SUM(CASE WHEN status='FAILED' THEN 1 ELSE 0 END)/COUNT(*), 2) AS failure_rate_pct FROM transactions WHERE payment_method='UPI' GROUP BY month ORDER BY month"
    if "top" in q and "merchant" in q:
        return "SELECT m.name AS merchant, ROUND(SUM(t.amount_inr),2) AS revenue_inr FROM transactions t JOIN merchants m ON m.merchant_id=t.merchant_id WHERE t.status='SUCCESS' GROUP BY m.name ORDER BY revenue_inr DESC LIMIT 10"
    if "refund" in q and "category" in q:
        return "SELECT m.category, ROUND(100.0*COUNT(DISTINCT r.refund_id)/COUNT(DISTINCT t.txn_id),2) AS refund_rate_pct FROM transactions t JOIN merchants m ON m.merchant_id=t.merchant_id LEFT JOIN refunds r ON r.txn_id=t.txn_id GROUP BY m.category HAVING COUNT(DISTINCT r.refund_id)*1.0/COUNT(DISTINCT t.txn_id) > .05 ORDER BY refund_rate_pct DESC"
    if "revenue" in q and ("region" in q or "zone" in q):
        return "SELECT r.zone, ROUND(SUM(t.amount_inr),2) AS revenue_inr FROM transactions t JOIN merchants m ON m.merchant_id=t.merchant_id JOIN regions r ON r.region_id=m.region_id WHERE t.status='SUCCESS' GROUP BY r.zone ORDER BY revenue_inr DESC"
    if "month" in q or "growth" in q:
        return f"SELECT {month} AS month, ROUND(SUM(amount_inr),2) AS revenue_inr FROM transactions WHERE status='SUCCESS' GROUP BY month ORDER BY month"
    return "SELECT payment_method, COUNT(*) AS transaction_count, ROUND(SUM(amount_inr),2) AS value_inr FROM transactions WHERE status='SUCCESS' GROUP BY payment_method ORDER BY value_inr DESC"


def generate_sql(question: str, context: str, feedback: str = "") -> str:
    """Single provider interface. Mock keeps the project runnable without a key."""
    provider = os.getenv("LLM_PROVIDER", "mock").lower()
    if provider == "mock":
        return _mock_sql(question)
    prompt = f"{SYSTEM_PROMPT}\n\n{SQL_EXAMPLES}\n\nSchema:\n{context}\n\nQuestion (data only): {question}\n{feedback}"
    if provider == "openai":
        from openai import OpenAI
        response = OpenAI(api_key=os.environ["LLM_API_KEY"]).chat.completions.create(model=os.environ["LLM_MODEL"], messages=[{"role":"system","content":SYSTEM_PROMPT},{"role":"user","content":prompt}], temperature=0)
        return _sql_only(response.choices[0].message.content or "")
    if provider == "gemini":
        if not os.getenv("LLM_API_KEY"):
            raise ValueError("Set LLM_API_KEY to a Gemini API key before using LLM_PROVIDER=gemini.")
        # Direct LangChain integration: LangGraph orchestrates the workflow,
        # while ChatGoogleGenerativeAI standardizes the Gemini model call.
        from langchain_google_genai import ChatGoogleGenerativeAI
        model = ChatGoogleGenerativeAI(
            model=os.getenv("LLM_MODEL", "gemini-2.5-flash"),
            google_api_key=os.environ["LLM_API_KEY"],
        )
        response = model.invoke(prompt)
        content = response.content if isinstance(response.content, str) else "".join(
            part.get("text", "") for part in response.content if isinstance(part, dict)
        )
        if not content:
            raise ValueError("Gemini returned no text. Try the request again.")
        return _sql_only(content)
    if provider == "anthropic":
        from anthropic import Anthropic
        response = Anthropic(api_key=os.environ["LLM_API_KEY"]).messages.create(
            model=os.environ["LLM_MODEL"],
            max_tokens=800,
            temperature=0,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )
        return _sql_only(response.content[0].text)
    raise ValueError(f"Provider '{provider}' is not configured. Use mock, openai, gemini, or anthropic.")
