import json
import logging
import re
import os


from dotenv import load_dotenv
from openai import OpenAI, OpenAIError
from sqlalchemy import inspect, text

from app.config import settings
from app.database import engine


from app.sql_guard import run_sql

load_dotenv()

logger = logging.getLogger(__name__)
client = OpenAI(
    api_key=os.getenv("XAI_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

def build_schema_text() -> str:
    inspector = inspect(engine)
    lines = []
    for table in inspector.get_table_names():
        cols = ", ".join(c["name"] for c in inspector.get_columns(table))
        lines.append(f"{table}({cols})")
    return "\n".join(lines)


def generate_sql(question: str) -> dict:
    system = (
        "You convert questions into one MySQL SELECT statement for this schema:\n"
        f"{build_schema_text()}\n"
        'Respond ONLY with JSON: {"intent": "<short description>", "sql": "<SELECT statement>"}. '
        "Never write INSERT, UPDATE, DELETE, DROP, or any statement that changes data."
    )
    try:
        response = client.chat.completions.create(
            model=settings.XAI_MODEL,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": question},
            ],
        )
        data = json.loads(response.choices[0].message.content)
    except (OpenAIError, json.JSONDecodeError) as exc:
        logger.error("LLM call failed: %s", exc)
        raise ValueError("The AI service failed or returned invalid output") from exc

    sql = str(data.get("sql", "")).strip().rstrip(";")
    if not re.match(r"^select\b", sql, re.IGNORECASE) or ";" in sql:
        raise ValueError("Generated SQL is not a single SELECT statement")
    return {"intent": data.get("intent", ""), "sql": sql}


def run_sql(sql: str) -> list[dict]:
    with engine.connect() as conn:
        result = conn.execute(text(sql))
        return [dict(row._mapping) for row in result]



    # this can do problem verryyy risky
PROMPT = """You turn questions into MySQL queries for this schema:
{schema}

Reply with JSON only:
{{"status": "sql" or "clarify" or "reject", "intent": "...", "question": "...", "options": [], "sql": "..."}}

Rules:
- If the request would add, change or delete data or tables, use "reject". Do not ask a question about it.
- Use "clarify" if different meanings would give different results.
  "top" or "best" without a measure is unclear. "recent" without a time period is unclear.
- For "clarify", "question" must be a new question you ask the user, never a copy of
  their request, for example "How far back should I look?". Give 2 to 4 options.
- For spend, sales or revenue, sum payments.amount where payment_status = 'Completed',
  and do not join order_items for that total.
- Otherwise use "sql" with one SELECT statement.
"""


def check_select(sql: str | None) -> str:
    if not sql or not isinstance(sql, str):
        raise ValueError("The AI did not return a SQL statement")
    sql = sql.strip().rstrip(";")
    if not re.match(r"^select\b", sql, re.IGNORECASE) or ";" in sql:
        raise ValueError("Only a single SELECT statement is allowed")
    return sql


def analyze(history: list, user_message: str) -> dict:
    messages = [
        {"role": "system", "content": PROMPT.format(schema=build_schema_text())},
        *history,
        {"role": "user", "content": user_message},
    ]
    try:
        response = client.chat.completions.create(
            model=settings.XAI_MODEL,
            response_format={"type": "json_object"},
            messages=messages,
        )
        data = json.loads(response.choices[0].message.content)
    except (OpenAIError, json.JSONDecodeError) as exc:
        logger.error("LLM call failed: %s", exc)
        raise ValueError("The AI service failed") from exc

    if data.get("status") == "reject":
        raise ValueError("This assistant can only read data.")

    if data.get("status") == "sql":
        data["sql"] = check_select(data.get("sql", ""))
    elif data.get("status") != "clarify" or not data.get("question"):
        raise ValueError("Invalid AI response")
    return data