import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from app.conversation import handle_message

logger = logging.getLogger(__name__)
router = APIRouter()


class ChatIn(BaseModel):
    question: str
    session_id: str | None = None


@router.post("/chat")
def chat(body: ChatIn):
    try:
        return handle_message(body.question, body.session_id)
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except SQLAlchemyError as exc:
        logger.error("SQL execution failed: %s", exc)
        raise HTTPException(status_code=400, detail="Generated SQL could not run")