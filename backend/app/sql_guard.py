import sqlglot
from sqlalchemy import URL, create_engine, text
from sqlglot import exp
from sqlglot.errors import SqlglotError

from app.config import settings

ALLOWED_TABLES = {"customers", "products", "orders", "order_items",
                  "payments", "employees", "regions"}
BLOCKED_FUNCTIONS = {"sleep", "benchmark", "load_file", "get_lock"}
MAX_ROWS = 100
TIMEOUT_MS = 5000

readonly_engine = create_engine(URL.create(
    "mysql+pymysql",
    username=settings.DB_READONLY_USER,
    password=settings.DB_READONLY_PASSWORD,
    host=settings.DB_HOST,
    port=int(settings.DB_PORT),
    database=settings.DB_NAME,
))


def validate_sql(sql: str) -> str:
    # 1. Parse
    try:
        statements = sqlglot.parse(sql, read="mysql")
    except SqlglotError as exc:
        raise ValueError("The SQL could not be parsed") from exc

    # 2. Only one SELECT
    if len(statements) != 1 or not isinstance(statements[0], (exp.Select, exp.Union)):
        raise ValueError("Only one SELECT statement is allowed")
    tree = statements[0]

    if any(n.args.get("into") or n.args.get("locks") for n in tree.find_all(exp.Select)):
        raise ValueError("SELECT INTO and locking reads are not allowed")

    for func in tree.find_all(exp.Anonymous):
        if func.name.lower() in BLOCKED_FUNCTIONS:
            raise ValueError(f"Function not allowed: {func.name}")

    # 3. Only our tables (CTE names are temporary tables made by the query)
    cte_names = {c.alias.lower() for c in tree.find_all(exp.CTE)}
    for table in tree.find_all(exp.Table):
        name = table.name.lower()
        if table.db or (name not in ALLOWED_TABLES and name not in cte_names):
            raise ValueError(f"Table not allowed: {table.name}")

    # 4. Limit the number of rows
    limit = tree.args.get("limit")
    value = limit.expression if limit else None
    if not (isinstance(value, exp.Literal) and value.is_int and int(value.this) <= MAX_ROWS):
        tree = tree.limit(MAX_ROWS)

    return tree.sql(dialect="mysql", comments=False)


def run_sql(sql: str) -> list[dict]:
    safe_sql = validate_sql(sql)
    with readonly_engine.connect() as conn:
        conn.execute(text(f"SET SESSION MAX_EXECUTION_TIME={TIMEOUT_MS}"))
        result = conn.execute(text(safe_sql.replace(":", r"\:")))
        return [dict(row._mapping) for row in result]