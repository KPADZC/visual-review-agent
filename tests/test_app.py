import unittest
import io
import os
from pathlib import Path
from unittest.mock import patch

from PIL import Image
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

    def test_closeai_submission_uses_configured_destination(self):
        path = str(Path(__file__).resolve().parents[1] / "app.py")
        image = io.BytesIO()
        Image.new("RGB", (32, 32), "white").save(image, "PNG")
        env = {"OPENAI_BASE_URL": "https://api.openai-proxy.org/v1", "OPENAI_API_KEY": "test-key-not-real"}
        with patch.dict(os.environ, env), patch("streamlit.file_uploader", return_value=image), \
                patch("openai.OpenAI") as client, \
                patch("review.review_image", return_value="## 整体评价\n主题清楚。") as review:
            app = AppTest.from_file(path).run()
            app.text_area[0].set_value("咖啡新品海报")
            next(widget for widget in app.text_input if widget.label == "目标用户（必填）").set_value("咖啡爱好者")
            app.button[0].click().run()
            self.assertEqual(len(app.exception), 0)
            self.assertEqual(client.call_args.kwargs["base_url"], env["OPENAI_BASE_URL"])
            self.assertEqual(client.call_args.kwargs["api_key"], env["OPENAI_API_KEY"])
            review.assert_called_once()
            self.assertTrue(any("发送给 CloseAI" in item.value for item in app.caption))
            self.assertEqual(app.session_state["review_report"], "## 整体评价\n主题清楚。")


if __name__ == "__main__":
    unittest.main()
