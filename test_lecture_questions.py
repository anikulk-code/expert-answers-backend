import json
import unittest
from pathlib import Path

from app.services.lecture_questions import (
    LECTURE_TAG,
    lecture_question_count,
    lecture_questions_for_explore,
    lecture_questions_matching,
    load_lecture_questions,
)


GUEST_VIDEO_IDS = [
    "2-qXCANxCOE",
    "u63oxIlJDQ4",
    "bkUfje0oQ-o",
    "t8TFX0GEgGY",
    "IsNuMDIrumg",
]


class LectureQuestionTests(unittest.TestCase):
    def test_lecture_catalog_is_empty(self):
        self.assertEqual(load_lecture_questions(), [])
        self.assertEqual(lecture_question_count(), 0)
        self.assertEqual(lecture_questions_for_explore(), [])

    def test_guest_lecture_videos_are_absent(self):
        catalog = json.dumps(load_lecture_questions())
        askswami = (Path(__file__).resolve().parent / "askswami_questions.json").read_text(
            encoding="utf-8"
        )
        for video_id in GUEST_VIDEO_IDS:
            self.assertNotIn(video_id, catalog)
            self.assertNotIn(video_id, askswami)

    def test_keyword_search_returns_no_lecture_rows(self):
        self.assertEqual(lecture_questions_matching("Huxley Vedanta Prabhavananda"), [])
        self.assertEqual(lecture_questions_matching("jivakoti"), [])

    def test_lecture_file_is_not_the_ask_swami_corpus(self):
        askswami = json.loads(
            (Path(__file__).resolve().parent / "askswami_questions.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertGreater(len(askswami), 0)
        self.assertEqual(LECTURE_TAG, "2026 Lectures")

    def test_empty_catalog_hides_lecture_tag_and_keeps_ask_swami_tags(self):
        from app.routers.tags import TagInfo, _tags_with_lectures

        ask_swami_tags = [
            TagInfo(tag="Advaita", count=3),
            TagInfo(tag="Consciousness", count=10),
            TagInfo(tag="Other", count=1),
        ]
        tags = _tags_with_lectures(ask_swami_tags)
        labels = [tag.tag for tag in tags]
        self.assertEqual(labels, ["Advaita", "Consciousness", "Other"])
        self.assertNotIn("2026 Lectures", labels)
        self.assertEqual(tags[-1].tag, "Other")
        self.assertEqual(
            [(tag.tag, tag.count) for tag in tags],
            [(tag.tag, tag.count) for tag in ask_swami_tags],
        )


if __name__ == "__main__":
    unittest.main()
