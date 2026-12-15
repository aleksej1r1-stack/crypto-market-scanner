import os
import unittest
from unittest.mock import patch

from security_utils import redact_secrets


class SecretRedactionTests(unittest.TestCase):
    def test_redacts_known_environment_secrets(self):
        with patch.dict(os.environ, {
            "CMC_API_KEY": "cmc-super-secret",
            "TELEGRAM_BOT_TOKEN": "telegram-super-secret",
            "GH_TOKEN": "github-super-secret",
            "HELIUS_API_KEY": "helius-super-secret",
        }):
            message = "cmc-super-secret telegram-super-secret github-super-secret helius-super-secret"
            redacted = redact_secrets(message)
        self.assertNotIn("super-secret", redacted)
        self.assertEqual(redacted.count("[REDACTED]"), 4)

    def test_redacts_key_token_and_bearer_values_in_urls_and_messages(self):
        message = "https://host.test/?api_key=abc123&token=xyz789 Authorization: Bearer ghp_secret"
        redacted = redact_secrets(message)
        for secret in ("abc123", "xyz789", "ghp_secret"):
            self.assertNotIn(secret, redacted)
        self.assertGreaterEqual(redacted.count("[REDACTED]"), 3)

    def test_redaction_preserves_safe_diagnostic_context_and_limits_length(self):
        result = redact_secrets("HTTP 503 from provider; retry later", limit=22)
        self.assertEqual(result, "HTTP 503 from provider")
        self.assertEqual(redact_secrets("safe context"), "safe context")


if __name__ == "__main__":
    unittest.main()
