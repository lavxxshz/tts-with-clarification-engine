import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from app.llm import generate_sql, run_sql

logger = logging.getLogger(__name__)
router = APIRouter()


class QuestionIn(BaseModel):
    question: str


@router.post("/query")
def ask(body: QuestionIn):
    try:
        plan = generate_sql(body.question)
        rows = run_sql(plan["sql"])
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except SQLAlchemyError as exc:
        logger.error("SQL execution failed: %s", exc)
        raise HTTPException(status_code=400, detail="Generated SQL could not run")
    except Exception as exc:
        logger.exception("Unexpected error in /query")
        raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}")
    return {
        "question": body.question,
        "intent": plan["intent"],
        "sql": plan["sql"],
        "rows": rows,
    }

    