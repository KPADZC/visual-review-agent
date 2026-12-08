import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class AppTests(unittest.TestCase):
    def test_page_renders_and_empty_submission_stays_local(self):
        path = str(Path(__file__).resolve().parents[1] / "app.py")
        with patch("openai.OpenAI") as client:
            app = AppTest.from_file(path).run()
            self.assertEqual(len(app.exception), 0)
            self.assertEqual(app.title[0].value, "视觉审稿助手")
            app.button[0].click().run()
            self.assertEqual(len(app.exception), 0)
            self.assertIn("请先上传", app.warning[0].value)
            client.assert_not_called()


if __name__ == "__main__":
    unittest.main()
