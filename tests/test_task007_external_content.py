import unittest
from pathlib import Path


class ExternalContentSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = Path("index.html").read_text(encoding="utf-8")

    def test_strategy_catalog_uses_text_content_not_html(self):
        start = self.html.index("function applyStrategyCatalog(")
        end = self.html.index("async function loadStrategyCatalog()", start)
        block = self.html[start:end]
        self.assertIn("status.textContent=", block)
        self.assertNotIn("status.innerHTML=", block)
        self.assertIn("button.dataset.strategySelect", block)
        self.assertIn("button.setAttribute('aria-pressed'", block)
        self.assertNotIn("innerHTML", block)

    def test_external_error_and_local_history_strings_are_escaped(self):
        self.assertIn("escapeHtml(d?.error||'очікування')", self.html)
        self.assertIn("escapeHtml(x.side)", self.html)
        self.assertIn("escapeHtml(x.status)", self.html)

    def test_news_urls_are_restricted_to_http_and_https(self):
        start = self.html.index("function safeHttpUrl(")
        end = self.html.index("function renderAIMarket(", start)
        helper = self.html[start:end]
        self.assertIn("url.protocol==='http:'||url.protocol==='https:'", helper)
        self.assertIn("const safeUrl=safeHttpUrl(n.url)", self.html)
        self.assertNotIn("a.href=n.url||'#'", self.html)


if __name__ == "__main__":
    unittest.main()
