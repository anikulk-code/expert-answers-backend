"""Lecture Q&A stored separately from the Ask Swami playlist corpus.

These rows have no answer-start time. The URL is the full video, and timestamp
is left empty so callers can omit &t= the same way Explore already does when a
video link has no &t= parameter.
"""

import json
from functools import lru_cache
from pathlib import Path
from typing import Dict, List

LECTURE_TAG = "2026 Lectures"
_LECTURE_PATH = Path(__file__).resolve().parents[2] / "lecture_questions.json"


@lru_cache(maxsize=1)
def load_lecture_questions() -> List[Dict]:
    if not _LECTURE_PATH.exists():
        return []
    with _LECTURE_PATH.open(encoding="utf-8") as source:
        rows = json.load(source)
    if not isinstance(rows, list):
        return []
    return rows


def lecture_question_count() -> int:
    return len(load_lecture_questions())


def format_lecture_question(item: Dict, thumbnail: str = None) -> Dict:
    """Shape a lecture row like an Explore question, with time left empty."""
    url = item.get("url") or ""
    if "&t=" in url:
        url = url.split("&t=")[0]
    return {
        "videoLink": url,
        "time": "",
        "speakers": item.get("speaker") or "",
        "date": item.get("publishedAt") or "",
        "region": None,
        "score": None,
        "answerViewPoint": None,
        "thumbnail": thumbnail,
        "questionTitle": item.get("question") or "",
        "playlistId": None,
    }


def lecture_questions_for_explore(include_thumbnails: bool = False) -> List[Dict]:
    questions = []
    for item in load_lecture_questions():
        thumbnail = None
        if include_thumbnails and item.get("video_id"):
            from app.services.youtube_service import get_video_thumbnail

            thumbnail = get_video_thumbnail(item["video_id"])
        questions.append(format_lecture_question(item, thumbnail))
    return questions


def lecture_questions_matching(query: str) -> List[Dict]:
    """Return lecture rows whose question or video title contains every query word."""
    words = [word for word in (query or "").lower().split() if word]
    if not words:
        return []
    matches = []
    for item in load_lecture_questions():
        haystack = " ".join(
            [
                item.get("question") or "",
                item.get("video_title") or "",
                item.get("speaker") or "",
            ]
        ).lower()
        if all(word in haystack for word in words):
            matches.append(item)
    return matches
