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


def validate_keyword_gate(data: dict[str, Any], draft_path: Path) -> list[str]:
    """Require a saved, complete keyword pool before validating a Listing draft."""
    errors: list[str] = []
    gate = data.get("keyword_gate")
    if not isinstance(gate, dict):
        return ["Missing keyword_gate. Build and save the keyword pool before validating a Listing draft."]

    for field in (
        "keyword_pool_saved",
        "primary_keyword_confirmed",
        "keyword_allocation_completed",
    ):
        if gate.get(field) is not True:
            errors.append(f"keyword_gate.{field} must be true before validating a Listing draft.")

    pool_path_value = gate.get("keyword_pool_path")
    if not isinstance(pool_path_value, str) or not pool_path_value.strip():
        return errors + ["keyword_gate.keyword_pool_path must reference a saved keyword pool JSON file."]

    pool_path = Path(pool_path_value)
    candidates = [pool_path] if pool_path.is_absolute() else [pool_path, draft_path.parent / pool_path]
    resolved_pool_path = next((candidate for candidate in candidates if candidate.is_file()), None)
    if resolved_pool_path is None:
        return errors + ["keyword_gate.keyword_pool_path does not exist."]

    try:
        keyword_pool = json.loads(resolved_pool_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return errors + [f"Cannot read keyword pool JSON: {error}"]

    if not isinstance(keyword_pool, dict):
        return errors + ["Keyword pool root must be a JSON object."]

    required_pool_fields = (
        "sku", "data_sources", "core_terms", "expanded_candidates", "competitor_candidates",
        "candidate_pool", "primary_keyword_comparison", "selected_primary_keyword",
        "final_keyword_tiers", "listing_allocation",
    )
    for field in required_pool_fields:
        if not keyword_pool.get(field):
            errors.append(f"Keyword pool is missing required content: {field}.")

    if keyword_pool.get("primary_keyword_confirmation") != "confirmed_by_user":
        errors.append("Keyword pool must record primary_keyword_confirmation as confirmed_by_user.")
    if keyword_pool.get("selected_primary_keyword") != data.get("primary_keyword"):
        errors.append("Listing primary_keyword must match keyword pool selected_primary_keyword.")
    listing_sku = data.get("product_identity", {}).get("sku") if isinstance(data.get("product_identity"), dict) else None
    if listing_sku and keyword_pool.get("sku") != listing_sku:
        errors.append("Listing SKU must match keyword pool SKU.")
    return errors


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

    errors.extend(validate_keyword_gate(data, draft_path))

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
        if len(subtitle) < 100:
            errors.append(f"{subtitle_key} 为 {len(subtitle)} 个字符，少于 100。")
        if len(subtitle) > 125:
            errors.append(f"{subtitle_key} 为 {len(subtitle)} 个字符，超过 125。")

    search_key, search_terms = first_text(data, SEARCH_TERM_KEYS)
    if search_terms is not None:
        metrics["search_terms_utf8_bytes"] = len(search_terms.encode("utf-8"))
        if len(search_terms.encode("utf-8")) < 200:
            errors.append(f"{search_key} 为 {len(search_terms.encode('utf-8'))} UTF-8 bytes，少于 200。")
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
