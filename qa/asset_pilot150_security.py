"""Pure checks: no credentials, Telegram calls or DB."""
import hashlib
import unittest
from unittest.mock import patch

from app.bot import asset_pilot150 as pilot


class PilotTests(unittest.TestCase):
    def test_invite_and_expiry(self):
        token = "x" * 32
        digest = hashlib.sha256(token.encode()).hexdigest()
        with patch.object(pilot, "INVITE_SHA256", digest):
            self.assertTrue(pilot.invite_matches(token, pilot.INVITE_UNTIL - 1))
            self.assertFalse(pilot.invite_matches(token, pilot.INVITE_UNTIL))
            self.assertFalse(pilot.invite_matches(token[:-1], pilot.INVITE_UNTIL - 1))

    def test_claim_cannot_be_forwarded_to_another_telegram_account(self):
        now = pilot.INVITE_UNTIL - pilot.TTL - 60
        claim = pilot.issue_claim("local-test-only", 123, now)
        self.assertTrue(pilot.valid_claim("local-test-only", 123, claim, now + 30))
        self.assertFalse(pilot.valid_claim("local-test-only", 456, claim, now + 30))
        self.assertFalse(pilot.valid_claim("not-the-key", 123, claim, now + 30))
        self.assertFalse(pilot.valid_claim("local-test-only", 123, claim, now + pilot.TTL))
        self.assertFalse(pilot.valid_claim("local-test-only", 123, claim + "!", now))


if __name__ == "__main__":
    unittest.main()
