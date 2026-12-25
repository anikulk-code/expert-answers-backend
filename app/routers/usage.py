import threading
import time
from collections import deque
from typing import Deque, Literal, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.feedback_service import send_feedback
from app.services.usage_service import track_event

router = APIRouter()


class RateLimit:
    """These endpoints are public, so cap how much a script can send through them.

    Per process, which is good enough at this site's size.
    """

    def __init__(self, max_calls: int, period_seconds: int):
        self.max_calls = max_calls
        self.period_seconds = period_seconds
        self.calls: Deque[float] = deque()
        self.lock = threading.Lock()

    def allow(self) -> bool:
        now = time.monotonic()
        with self.lock:
            while self.calls and now - self.calls[0] > self.period_seconds:
                self.calls.popleft()
            if len(self.calls) >= self.max_calls:
                return False
            self.calls.append(now)
            return True


event_limit = RateLimit(max_calls=300, period_seconds=60)
feedback_limit = RateLimit(max_calls=30, period_seconds=3600)


class UsageEvent(BaseModel):
    type: Literal["page_view", "search", "video_click"]
    visitId: str = Field(..., max_length=64)
    path: str = Field(..., max_length=300)
    referrer: Optional[str] = Field(None, max_length=200)  # host name only
    source: Optional[str] = Field(None, max_length=100)  # utm_source
    question: Optional[str] = Field(None, max_length=1000)
    searchStatus: Optional[str] = Field(None, max_length=40)
    resultCount: Optional[int] = Field(None, ge=0, le=100)
    durationMs: Optional[int] = Field(None, ge=0, le=600000)


class Feedback(BaseModel):
    message: str = Field(..., max_length=4000)
    contact: Optional[str] = Field(None, max_length=200)
    path: Optional[str] = Field(None, max_length=300)


@router.post("/events", status_code=202)
def record_event(event: UsageEvent):
    """Record an anonymous usage event."""
    if event_limit.allow():
        track_event(event.model_dump())
    return {"accepted": True}


@router.post("/feedback", status_code=201)
def record_feedback(feedback: Feedback):
    """Email visitor feedback. The visitor is told if it could not be sent."""
    message = feedback.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Feedback cannot be empty")
    if not feedback_limit.allow():
        raise HTTPException(status_code=429, detail="Too many requests")
    try:
        send_feedback(message, (feedback.contact or "").strip() or None, feedback.path)
    except Exception as e:
        print(f"[feedback] NOT sent: {type(e).__name__}")
        raise HTTPException(status_code=503, detail="Feedback could not be sent")
    return {"sent": True}
