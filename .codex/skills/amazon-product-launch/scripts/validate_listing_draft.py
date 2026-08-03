#!/usr/bin/env python3
"""Validate a human-review Amazon Listing draft without making external changes."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

TITLE_KEYS = ("title", "product_title")
SUBTITLE_KEYS = ("subtitle", "product_subtitle")
SEARCH_TERM_KEYS = ("search_terms", "generic_keywords")


def first_text(data: dict[str, Any], keys: tuple[str, ...]) -> tuple[str, str | None]:
    for key in keys:
        value = data.get(key)
        if value is not None:
            return key, value if isinstance(value, str) else ""
    return "", None


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: validate_listing_draft.py <draft.json>", file=sys.stderr)
        return 2

    draft_path = Path(sys.argv[1])
    try:
        data = json.loads(draft_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(json.dumps({"status": "error", "errors": [str(error)]}, ensure_ascii=False))
        return 2

    if not isinstance(data, dict):
        print(json.dumps({"status": "error", "errors": ["根节点必须是 JSON 对象。"]}, ensure_ascii=False))
        return 2

    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, int] = {}

    title_key, title = first_text(data, TITLE_KEYS)
    if title is None:
        errors.append("缺少 title 或 product_title。")
    elif not title.strip():
        errors.append(f"{title_key} 不能为空。")
    else:
        metrics["title_characters"] = len(title)
        if len(title) > 75:
            errors.append(f"{title_key} 为 {len(title)} 个字符，超过 75。")

    subtitle_key, subtitle = first_text(data, SUBTITLE_KEYS)
    if subtitle is not None:
        metrics["subtitle_characters"] = len(subtitle)
        if len(subtitle) > 125:
            errors.append(f"{subtitle_key} 为 {len(subtitle)} 个字符，超过 125。")

    search_key, search_terms = first_text(data, SEARCH_TERM_KEYS)
    if search_terms is not None:
        metrics["search_terms_utf8_bytes"] = len(search_terms.encode("utf-8"))
        if len(search_terms.encode("utf-8")) > 250:
            errors.append(f"{search_key} 为 {len(search_terms.encode('utf-8'))} UTF-8 bytes，超过 250。")
        if "  " in search_terms or search_terms != search_terms.strip():
            warnings.append(f"{search_key} 应使用单个英文空格分隔，且不应有首尾空格。")
        lowered = search_terms.lower()
        if "asin" in lowered:
            errors.append(f"{search_key} 不得包含 ASIN。")
        if any(token in lowered for token in ("sale", "discount", "free shipping", "% off")):
            warnings.append(f"{search_key} 可能包含促销词，需人工复核。")

    verification_status = data.get("verification_status")
    unknown_facts = data.get("unverified_claims", [])
    if unknown_facts and verification_status != "Draft — Needs Verification":
        errors.append("存在 unverified_claims 时，verification_status 必须为 Draft — Needs Verification。")
    if verification_status not in (None, "Verified", "Draft — Needs Verification"):
        warnings.append("verification_status 应为 Verified 或 Draft — Needs Verification。")

    result = {
        "status": "pass" if not errors else "fail",
        "metrics": metrics,
        "errors": errors,
        "warnings": warnings,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
