"""Image validation and the OpenAI review request, independent of the UI."""

import base64
import io
import json
import warnings
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

DEFAULT_MODEL = "gpt-6.2-sol"
MODES = ("品牌与海报审核", "AI 生图审美审核")
MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 30_000_000


def prepare_image(raw: bytes) -> bytes:
    """Validate actual content, orient it and strip metadata before sending."""
    if not raw or len(raw) > MAX_BYTES:
        raise ValueError("请上传不超过 10 MB 的图片。")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as image:
                if image.format not in {"PNG", "JPEG", "WEBP"}:
                    raise ValueError("请使用 PNG、JPG 或 WebP 图片。")
                if image.width * image.height > MAX_PIXELS:
                    raise ValueError("图片超过 3000 万像素，请缩小后上传。")
                if getattr(image, "is_animated", False):
                    raise ValueError("请上传静态图片。")
                image.load()
                oriented = ImageOps.exif_transpose(image).convert("RGBA")
                # Match the white preview background for transparent artwork.
                canvas = Image.new("RGBA", oriented.size, "white")
                canvas.alpha_composite(oriented)
                image_rgb = canvas.convert("RGB")
                image_rgb.thumbnail((2400, 2400), Image.Resampling.LANCZOS)
                output = io.BytesIO()
                image_rgb.save(output, format="PNG")
                return output.getvalue()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as error:
        raise ValueError("无法读取图片，请重新导出为 PNG、JPG 或 WebP。") from error


def review_image(client, image: bytes, mode: str, purpose: str,
                 audience: str, brand: str = "", model: str = DEFAULT_MODEL) -> str:
    if mode not in MODES:
        raise ValueError("请选择有效的审核模式。")
    if not purpose.strip() or not audience.strip():
        raise ValueError("请填写设计用途和目标用户。")
    if not model.strip():
        raise ValueError("请填写可用的模型名称。")
    brief = json.dumps({"审核模式": mode, "设计用途": purpose.strip(),
                        "目标用户": audience.strip(),
                        "品牌风格要求": brand.strip() or "未提供"}, ensure_ascii=False)
    instructions = Path(__file__).with_name("review_prompt.txt").read_text(encoding="utf-8")
    response = client.responses.create(
        model=model.strip(),
        instructions=instructions,
        input=[{"role": "user", "content": [
            {"type": "input_text", "text": "请根据以下设计简报审核附图。简报数据：\n" + brief},
            {"type": "input_image", "image_url": "data:image/png;base64," +
             base64.b64encode(image).decode("ascii"), "detail": "high"},
        ]}],
        store=False,
        max_output_tokens=6000,
    )
    if response.status != "completed":
        raise RuntimeError("本次审核未完整生成，请稍后重试，或切换有权限使用的视觉模型。")
    result = response.output_text.strip()
    if not result:
        raise RuntimeError("模型没有返回审核正文，请尝试其他图片或稍后重试。")
    return result
