import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import ai_market_brief


class NewsTranslationCacheTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.cache_path = Path(self.temp_dir.name) / "news-translation-cache.json"
        self.path_patch = patch.object(ai_market_brief, "TRANSLATION_CACHE_PATH", self.cache_path)
        self.path_patch.start()
        ai_market_brief.TRANSLATION_CACHE.clear()

    def tearDown(self):
        ai_market_brief.TRANSLATION_CACHE.clear()
        self.path_patch.stop()
        self.temp_dir.cleanup()

    def test_successful_translation_is_persisted_and_reused(self):
        original = "Bitcoin rally continues"
        translated = "Біткоїн продовжує зростати"
        response = [[[translated]]]

        with patch.object(ai_market_brief, "get_json", return_value=response) as request:
            self.assertEqual(ai_market_brief.translate_to_ukrainian(original), translated)
            self.assertEqual(request.call_count, 1)

        ai_market_brief.save_translation_cache()
        ai_market_brief.TRANSLATION_CACHE.clear()
        self.assertEqual(ai_market_brief.load_translation_cache(), 1)

        with patch.object(ai_market_brief, "get_json", side_effect=AssertionError("cache miss")):
            self.assertEqual(ai_market_brief.translate_to_ukrainian(original), translated)

    def test_failed_translation_is_not_cached(self):
        original = "Bitcoin rally continues"

        with patch.object(ai_market_brief, "get_json", side_effect=RuntimeError("HTTP 429")) as request:
            self.assertEqual(ai_market_brief.translate_to_ukrainian(original), original)

        self.assertEqual(request.call_count, 2)
        self.assertNotIn(original.casefold(), ai_market_brief.TRANSLATION_CACHE)

    def test_expired_cache_entry_is_ignored(self):
        key = "bitcoin rally continues"
        self.cache_path.write_text(json.dumps({
            key: {
                "translation": "Застарілий переклад",
                "cachedAt": time.time() - ai_market_brief.TRANSLATION_CACHE_TTL_SECONDS - 1,
            }
        }), encoding="utf-8")

        self.assertEqual(ai_market_brief.load_translation_cache(), 0)

        with patch.object(ai_market_brief, "get_json", return_value=[[["Новий переклад"]]]) as request:
            self.assertEqual(
                ai_market_brief.translate_to_ukrainian("Bitcoin rally continues"),
                "Новий переклад",
            )
        self.assertEqual(request.call_count, 1)


if __name__ == "__main__":
    unittest.main()
