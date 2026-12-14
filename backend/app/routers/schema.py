import logging

from fastapi import APIRouter
from sqlalchemy import inspect

from app.database import engine

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/schema")
def get_schema():
    try:
        inspector = inspect(engine)
        result = {}
        for table in inspector.get_table_names():
            result[table] = {
                "columns": [col["name"] for col in inspector.get_columns(table)],
                "foreign_keys": [
                    {
                        "columns": fk["constrained_columns"],
                        "references": fk["referred_table"],
                    }
                    for fk in inspector.get_foreign_keys(table)
                ],
            }
        return {"status": "ok", "tables": result}
    except Exception as exc:
        logger.error("Schema inspection failed: %s", exc)
        return {"status": "error", "detail": "Could not read database schema"}