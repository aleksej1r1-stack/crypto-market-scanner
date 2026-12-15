import unittest
from pathlib import Path


class BrowserNotificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = Path("index.html").read_text(encoding="utf-8")

    def test_button_is_described_as_signal_notifications(self):
        self.assertIn('id="notifyBtn">🔔 Сигнали браузера', self.html)
        self.assertIn("Отримувати сповіщення про нові середньострокові LONG/SHORT кандидати", self.html)

    def test_new_signal_notifications_use_deduplication_storage(self):
        start = self.html.index("function notifyNewSignals(){")
        end = self.html.index("function setNotifyEnabled(value)", start)
        block = self.html[start:end]
        self.assertIn("new Notification('Новий '+side", block)
        self.assertIn("csp_notified_signals_v1", block)
        self.assertIn("known.has(key)", block)


if __name__ == "__main__":
    unittest.main()
