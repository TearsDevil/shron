"""Fast refusal-path tests only. No database or filesystem writes."""
import os
import unittest
from unittest.mock import patch

import shron074_checkpoint as qa


class CheckpointGuards(unittest.TestCase):
    def test_exact_ten_supported_stages(self):
        self.assertEqual(len(set(qa.STAGES)), 10)

    def test_no_opt_in_fails_before_git_or_database(self):
        with patch("sys.argv", ["checkpoint", "save", "/tmp", "none", "ridge-trophy"]), \
                patch.dict(os.environ, {}, clear=True), patch.object(qa, "run") as run:
            with self.assertRaisesRegex(ValueError, "opt-in"):
                qa.main()
            run.assert_not_called()

    def test_nonprivate_endpoints_are_rejected_after_opt_in(self):
        for endpoint in ("/tmp", "/var/run/postgresql", "127.0.0.1"):
            with self.subTest(endpoint=endpoint):
                with self.assertRaises((ValueError, FileNotFoundError)):
                    qa.checked_socket(endpoint)


if __name__ == "__main__":
    unittest.main()
