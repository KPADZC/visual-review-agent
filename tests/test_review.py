import base64
import io
import json
import unittest

import httpx
from openai import OpenAI
from PIL import Image

from review import MODES, prepare_image, review_image


def fixture_image():
    stream = io.BytesIO()
    image = Image.new("RGBA", (48, 32), (255, 0, 0, 0))
    image.save(stream, format="PNG")
    return stream.getvalue()


class ReviewTests(unittest.TestCase):
    def test_transparency_matches_white_preview(self):
        prepared = prepare_image(fixture_image())
        with Image.open(io.BytesIO(prepared)) as image:
            self.assertEqual(image.getpixel((0, 0)), (255, 255, 255))
            self.assertEqual(image.size, (48, 32))

    def test_rejects_invalid_and_oversized_files(self):
        for raw in (b"not an image", b"", b"0" * (10 * 1024 * 1024 + 1)):
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                prepare_image(raw)

    def test_resizes_large_image(self):
        stream = io.BytesIO()
        Image.new("RGB", (3000, 1000), "blue").save(stream, "PNG")
        with Image.open(io.BytesIO(prepare_image(stream.getvalue()))) as image:
            self.assertEqual(image.size, (2400, 800))

    def make_client(self, payload, requests):
        def handle(request):
            requests.append(json.loads(request.content))
            return httpx.Response(200, json=payload)
        return OpenAI(api_key="test-key-not-real", max_retries=0,
                      http_client=httpx.Client(transport=httpx.MockTransport(handle)))

    def test_actual_sdk_serializes_image_brief_and_no_storage(self):
        requests = []
        payload = {"id": "resp_test", "object": "response", "created_at": 0,
                   "status": "completed", "model": "test-model", "output": [{
                       "type": "message", "id": "msg_test", "role": "assistant",
                       "status": "completed", "content": [{"type": "output_text",
                           "text": "## 整体评价\n主题清楚。", "annotations": []}]}]}
        image = prepare_image(fixture_image())
        with self.make_client(payload, requests) as client:
            result = review_image(client, image, MODES[1], "新品海报", "咖啡爱好者", "温暖", "test-model")
        self.assertIn("整体评价", result)
        request = requests[0]
        self.assertFalse(request["store"])
        content = request["input"][0]["content"]
        self.assertIn("新品海报", content[0]["text"])
        self.assertIn(MODES[1], content[0]["text"])
        self.assertEqual(base64.b64decode(content[1]["image_url"].split(",")[1]), image)
        self.assertIn("最多列出 3 个", request["instructions"])

    def test_partial_response_is_not_presented_as_complete(self):
        payload = {"id": "resp_test", "object": "response", "created_at": 0,
                   "status": "incomplete", "model": "test-model", "output": []}
        with self.make_client(payload, []) as client, self.assertRaises(RuntimeError):
            review_image(client, b"image", MODES[0], "海报", "访客")

    def test_missing_brief_does_not_call_api(self):
        with self.assertRaises(ValueError):
            review_image(None, b"image", MODES[0], " ", "访客")


if __name__ == "__main__":
    unittest.main()
