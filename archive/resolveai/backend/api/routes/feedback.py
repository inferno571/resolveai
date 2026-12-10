"""Feedback records usefulness. TA approval is the only lab publishing operation."""
from fastapi import APIRouter, HTTPException
from sqlite3 import IntegrityError
from db.database import create_feedback, get_feedback_for_query
from db.models import FeedbackCreate, FeedbackRead

router = APIRouter()

@router.post("/feedback", response_model=FeedbackRead)
async def submit_feedback(feedback: FeedbackCreate):
    try:
        return create_feedback(feedback)
    except IntegrityError as exc:
        raise HTTPException(404,"Issue not found.") from exc

@router.get("/feedback/{query_id}", response_model=list[FeedbackRead])
async def get_feedback(query_id: str):
    return get_feedback_for_query(query_id)
