"""Validate configured API destinations before sending credentials or images."""

from urllib.parse import urlsplit

DEFAULT_BASE_URL = "https://api.openai.com/v1"


def api_endpoint(value):
    base_url = value.strip().rstrip("/")
    try:
        parts = urlsplit(base_url)
        valid = (parts.scheme == "https" and parts.hostname and parts.port != 0
                 and not parts.username and not parts.password
                 and not parts.query and not parts.fragment
                 and not any(char.isspace() for char in base_url))
    except ValueError:
        valid = False
    if not valid:
        raise ValueError("OPENAI_BASE_URL 应为 HTTPS 接口地址，不包含账号密码、查询参数或片段。")
    provider = {"api.openai.com": "OpenAI", "api.openai-proxy.org": "CloseAI"}.get(
        parts.hostname, parts.hostname)
    return base_url, provider
