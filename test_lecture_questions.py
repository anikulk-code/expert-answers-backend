import json
import unittest
from pathlib import Path

from app.services.lecture_questions import (
    LECTURE_TAG,
    format_lecture_question,
    lecture_question_count,
    lecture_questions_for_explore,
    lecture_questions_matching,
    load_lecture_questions,
)


VIDEO_IDS = [
    "2-qXCANxCOE",
    "u63oxIlJDQ4",
    "bkUfje0oQ-o",
    "t8TFX0GEgGY",
    "IsNuMDIrumg",
]


class LectureQuestionTests(unittest.TestCase):
    def test_five_videos_are_present_in_order(self):
        seen = []
        for row in load_lecture_questions():
            if row["video_id"] not in seen:
                seen.append(row["video_id"])
        self.assertEqual(seen, VIDEO_IDS)

    def test_no_answer_start_time_or_timestamp_url(self):
        for row in load_lecture_questions():
            self.assertEqual(row.get("timestamp"), "")
            self.assertNotIn("&t=", row.get("url", ""))
            self.assertNotIn("?t=", row.get("url", ""))
            formatted = format_lecture_question(row)
            self.assertEqual(formatted["time"], "")
            self.assertNotIn("&t=", formatted["videoLink"])
            self.assertIsNone(formatted["playlistId"])

    def test_explore_rows_keep_recorded_question_text(self):
        rows = lecture_questions_for_explore()
        self.assertEqual(len(rows), lecture_question_count())
        self.assertGreaterEqual(len(rows), 5)
        self.assertTrue(all(row["questionTitle"] for row in rows))
        self.assertTrue(all(row["time"] == "" for row in rows))

    def test_comment_only_turns_are_not_stored_as_questions(self):
        text = " ".join(row["question"] for row in load_lecture_questions())
        self.assertNotIn("comment, not a question", text)
        self.assertNotIn("cycling peloton", text)

    def test_keyword_match_finds_a_recorded_lecture_question(self):
        matches = lecture_questions_matching("Huxley Vedanta Prabhavananda")
        self.assertTrue(matches)
        self.assertEqual(matches[0]["video_id"], "2-qXCANxCOE")

    def test_lecture_file_is_not_the_ask_swami_corpus(self):
        askswami = json.loads(
            (Path(__file__).resolve().parent / "askswami_questions.json").read_text(
                encoding="utf-8"
            )
        )
        askswami_urls = " ".join(item.get("url", "") for item in askswami)
        for video_id in VIDEO_IDS:
            self.assertNotIn(video_id, askswami_urls)
        self.assertEqual(LECTURE_TAG, "2026 Lectures")

    def test_lecture_tag_is_added_without_replacing_other(self):
        from app.routers.tags import TagInfo, _tags_with_lectures

        tags = _tags_with_lectures(
            [TagInfo(tag="Advaita", count=3), TagInfo(tag="Other", count=1)]
        )
        labels = [tag.tag for tag in tags]
        self.assertIn("2026 Lectures", labels)
        self.assertEqual(labels[-1], "Other")
        lecture = next(tag for tag in tags if tag.tag == "2026 Lectures")
        self.assertEqual(lecture.count, lecture_question_count())


if __name__ == "__main__":
    unittest.main()
