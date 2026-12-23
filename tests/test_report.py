import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from run_nina_daily import run


class ReportTests(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    @patch("nina_daily.runner.validate_login")
    @patch("nina_daily.runner.fetch_new_videos")
    @patch("nina_daily.model_provider.NinaModelProvider.chat_completion")
    def test_report_and_same_day_replay(self, chat, fetch, login):
        video = dict(aid=42, tag="东方Project", title="A & B", duration="2:01",
                     description="<script>bad()</script>", author="Example")
        fetch.return_value = [video, video, dict(video, aid=51, tag="Other")]
        chat.return_value = "<a>"
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".env").write_text("NINADAILY_API_KEY=test-only\nNINADAILY_SESSDATA=test-session\n", encoding="utf8")
            self.assertEqual(run(root), 0)
            self.assertEqual(run(root), 0)
            login.assert_called_once()
            chat.assert_called_once()
            report = next((root / "data/reports").glob("*.html")).read_text(encoding="utf8")
            self.assertIn("A &amp; B", report)
            self.assertNotIn("<script>bad()", report)
            self.assertNotIn("test-session", report)
            self.assertNotIn("test-only", report)
