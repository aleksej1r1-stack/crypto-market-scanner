from pathlib import Path
import re
import unittest


class Task048SiteLoadingTests(unittest.TestCase):
    def test_removed_quick_navigation_is_not_referenced_by_dashboard_bootstrap(self):
        html = Path("index.html").read_text(encoding="utf-8")
        scripts = re.findall(
            r"<script\\b(?![^>]*\\bsrc=)[^>]*>([\\s\\S]*?)</script>",
            html,
            re.IGNORECASE,
        )
        self.assertEqual(len(scripts), 1, "dashboard must have exactly one inline script")
        self.assertNotRegex(
            scripts[0],
            r"\\bquick\\s*\\.\\s*addEventListener",
            "removed quick-nav element must not be referenced during startup",
        )


if __name__ == "__main__":
    unittest.main()
