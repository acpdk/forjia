"""Rough token counts, used to report how much a digest saved.

Text: about four characters per token for English and code (common practice; every tokenizer
differs). Images: Claude's documented formula, one visual token per 28x28 block, with the
long edge and token count capped (https://platform.claude.com/docs/en/build-with-claude/vision,
checked 2026-12-19). Other vendors bill images differently; the numbers compare sizes, they
are not a bill.
"""

from __future__ import annotations

import json
import math

CHARS_PER_TOKEN = 4
PATCH = 28
MAX_LONG_EDGE = 2576
MAX_IMAGE_TOKENS = 4784


def text_tokens(text: str | int) -> int:
    """Estimated tokens for a string, or for a character count."""
    chars = text if isinstance(text, int) else len(text)
    return math.ceil(chars / CHARS_PER_TOKEN)


def json_tokens(value) -> int:
    return text_tokens(json.dumps(value, default=str))


def image_tokens(width: int, height: int) -> int:
    """Visual tokens for an image after the model's own downscale."""
    long_edge = max(width, height)
    if long_edge > MAX_LONG_EDGE:
        scale = MAX_LONG_EDGE / long_edge
        width, height = max(1, int(width * scale)), max(1, int(height * scale))
    tokens = math.ceil(width / PATCH) * math.ceil(height / PATCH)
    if tokens > MAX_IMAGE_TOKENS:
        scale = math.sqrt(MAX_IMAGE_TOKENS / tokens)
        tokens = math.ceil(width * scale / PATCH) * math.ceil(height * scale / PATCH)
    return min(tokens, MAX_IMAGE_TOKENS)


def saving(raw: int, digest: int) -> dict:
    share = 0.0 if raw <= 0 else max(0.0, 1 - digest / raw)
    return {"raw_tokens_est": raw, "digest_tokens_est": digest, "saved_share": round(share, 2)}
