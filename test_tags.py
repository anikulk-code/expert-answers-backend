import unittest

from app.routers.tags import (
    _EXPLORE_CACHE_VERSION,
    _compute_tags_from_items,
    _read_explore_cache_doc,
)


class FakeContainer:
    def __init__(self, doc):
        self.doc = doc

    def read_item(self, **_kwargs):
        return self.doc


class ExploreTopicsTests(unittest.TestCase):
    def test_promoted_topics_are_counted_and_removed_from_other(self):
        items = [
            {"topics": ["Fear"]},
            {"topics": ["knowledge", "ignorance"]},
            {"topics": ["advaita vedanta"]},
            {"topics": ["birth"]},
            {"topics": ["afterlife"]},
            {"topics": ["non-dualism"]},
            {"topics": ["unmapped topic"]},
        ]

        counts = {tag.tag: tag.count for tag in _compute_tags_from_items(items)}

        self.assertEqual(counts["Emotions"], 1)
        self.assertEqual(counts["Knowledge & Ignorance"], 1)
        self.assertEqual(counts["Advaita"], 1)
        self.assertEqual(counts["Reincarnation"], 2)
        self.assertNotIn("Afterlife", counts)
        self.assertEqual(counts["Non-Duality"], 1)
        self.assertEqual(counts["Other"], 1)

    def test_stale_persisted_topic_mapping_is_rejected(self):
        stale_doc = {"version": _EXPLORE_CACHE_VERSION - 1, "items": []}

        self.assertIsNone(_read_explore_cache_doc(FakeContainer(stale_doc)))

    def test_current_persisted_topic_mapping_is_accepted(self):
        current_doc = {"version": _EXPLORE_CACHE_VERSION, "items": []}

        self.assertEqual(_read_explore_cache_doc(FakeContainer(current_doc)), current_doc)


if __name__ == "__main__":
    unittest.main()
