import unittest
from app.bot.feedback151 import feedback_invite


class Feedback151Test(unittest.TestCase):
    def test_only_exact_telegram_invites(self):
        official = "https://t.me/+localQA_1234"
        self.assertEqual(feedback_invite(official), official)
        for value in ("", "http://t.me/+localQA_1234", official + "?q=1",
                      official + '"', "https://t.me.example.com/+localQA_1234", "https://t.me/ShRonBot",
                      "https://fake@t.me/+localQA_1234", official + "#a"):
            self.assertEqual(feedback_invite(value), "")


if __name__ == "__main__":
    unittest.main()
