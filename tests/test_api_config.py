import unittest

from api_config import DEFAULT_BASE_URL, api_endpoint


class EndpointTests(unittest.TestCase):
    def test_closeai_endpoint_keeps_v1_and_labels_provider(self):
        self.assertEqual(api_endpoint(" https://api.openai-proxy.org/v1/ "),
                         ("https://api.openai-proxy.org/v1", "CloseAI"))

    def test_official_default_is_preserved(self):
        self.assertEqual(api_endpoint(DEFAULT_BASE_URL), (DEFAULT_BASE_URL, "OpenAI"))

    def test_rejects_insecure_malformed_or_embedded_credentials(self):
        for url in ("http://api.example.com/v1", "", "api.example.com", "https://",
                    "https://user:key@api.example.com/v1", "https://api.example.com/v1?key=test",
                    "https://api.example.com/v1#test", "https://api.example.com:bad/v1",
                    "https://api.example.com /v1"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                api_endpoint(url)
