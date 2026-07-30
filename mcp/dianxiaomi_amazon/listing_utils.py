"""
Shared utilities for Dianxiaomi Amazon Listing automation.

Codex is expected to generate the listing JSON. This module only validates,
normalizes and documents the JSON structure that filler.py can consume.
"""
from __future__ import annotations

from typing import Any


SUPPORTED_FIELDS: dict[str, str] = {
    "title": "Amazon product title. English. Max 200 characters.",
    "product_identifier": "Short SKU-like identifier used for Parent SKU fallback.",
    "sku": "Optional SKU. If provided by the UI, it can override product_identifier.",
    "product_id_type": "EAN / UPC / ASIN etc. Default: EAN. Product ID itself is still usually manual.",
    "brand": "Brand name.",
    "manufacturer": "Manufacturer name. Defaults to brand if omitted.",
    "sales_form": "single or variation. Default: single.",
    "color": "Product color, e.g. Black / White / Blue.",
    "description": "Long plain-text product description. Max 2000 chars recommended.",
    "product_description": "Alias for description.",
    "bullet_points": "Array of 5 bullet point strings.",
    "standard_price": "Selling price in USD. Number or null. Do not invent.",
    "quantity": "Inventory quantity. Default: 100.",
    "condition_type": "Default: new_new.",
    "product_type": "Amazon product type code if known, e.g. HOME / KITCHEN / LUGGAGE.",
    "item_keywords": "Amazon item type keyword if known.",
    "search_terms": "Search terms string, max 250 chars. List is also accepted and joined by spaces.",
    "shipping_channel": "Default: FBM.",
    "package_length": "Package length in cm. Optional.",
    "package_width": "Package width in cm. Optional.",
    "package_height": "Package height in cm. Optional.",
    "package_weight": "Package weight in kg. Optional.",
    "image_urls": "Image URLs for human reference. filler.py does not upload images automatically.",
}

REQUIRED_OR_STRONGLY_RECOMMENDED = [
    "title",
    "brand",
    "manufacturer",
    "description",
    "bullet_points",
    "standard_price",
    "quantity",
    "search_terms",
]

EXAMPLE_LISTING: dict[str, Any] = {
    "title": "Bluetooth 5.3 Wireless Earbuds with Noise Cancelling, 40H Playtime, IPX7 Waterproof, Black",
    "product_identifier": "SoundWave Wireless Earbuds Black",
    "product_id_type": "EAN",
    "brand": "SoundWave",
    "manufacturer": "SoundWave",
    "sales_form": "single",
    "color": "Black",
    "description": "Experience clear wireless audio with Bluetooth 5.3 earbuds designed for workouts, commuting, and daily calls. The ergonomic in-ear design, long battery life, and water-resistant build make them suitable for everyday use.",
    "bullet_points": [
        "Bluetooth 5.3 Connection: Stable wireless pairing with low latency for music, calls, and video.",
        "Long Battery Life: Up to 40 hours total playtime with the charging case.",
        "Noise Cancelling Calls: Built-in microphones help reduce background noise during calls.",
        "IPX7 Waterproof Design: Resists sweat and rain for gym, running, and outdoor use.",
        "Comfortable Fit: Lightweight earbuds with multiple ear tip sizes for daily wear.",
    ],
    "standard_price": 39.99,
    "quantity": 100,
    "condition_type": "new_new",
    "product_type": "HEADPHONES",
    "item_keywords": "wireless-earbuds-bluetooth",
    "search_terms": "wireless earbuds bluetooth noise cancelling sport earphones waterproof",
    "shipping_channel": "FBM",
    "package_length": 10,
    "package_width": 10,
    "package_height": 6,
    "package_weight": 0.12,
    "image_urls": [],
}


def _to_float_or_none(value: Any) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace("$", "").replace(",", "")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _to_int(value: Any, default: int = 100) -> int:
    if value is None or value == "":
        return default
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return default


def _string_or_empty(value: Any, max_len: int | None = None) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if max_len is not None:
        return text[:max_len]
    return text


def normalize_attributes(attrs: dict[str, Any]) -> dict[str, Any]:
    """Return a safe, filler.py-compatible listing JSON object."""
    if not isinstance(attrs, dict):
        raise TypeError("attributes must be a JSON object")

    normalized = dict(attrs)

    # Aliases commonly produced by Codex or user edits.
    if "bullets" in normalized and "bullet_points" not in normalized:
        normalized["bullet_points"] = normalized.pop("bullets")
    if "price" in normalized and "standard_price" not in normalized:
        normalized["standard_price"] = normalized.pop("price")
    if "keywords" in normalized and "search_terms" not in normalized:
        normalized["search_terms"] = normalized.pop("keywords")
    if "sku" in normalized and not normalized.get("product_identifier"):
        normalized["product_identifier"] = normalized.get("sku")
    if "product_description" in normalized and not normalized.get("description"):
        normalized["description"] = normalized.get("product_description")

    normalized["title"] = _string_or_empty(normalized.get("title"), 200)
    normalized["product_id_type"] = _string_or_empty(normalized.get("product_id_type") or "EAN")
    normalized["brand"] = _string_or_empty(normalized.get("brand"))
    normalized["manufacturer"] = _string_or_empty(normalized.get("manufacturer") or normalized.get("brand"))

    sales_form = _string_or_empty(normalized.get("sales_form") or "single").lower()
    if sales_form in {"单品", "single", "normal", "one"}:
        sales_form = "single"
    elif sales_form in {"多变种", "variation", "variant", "variants"}:
        sales_form = "variation"
    normalized["sales_form"] = sales_form

    normalized["color"] = _string_or_empty(normalized.get("color"))
    normalized["description"] = _string_or_empty(normalized.get("description") or normalized.get("product_description"), 2000)

    bullets = normalized.get("bullet_points") or []
    if isinstance(bullets, str):
        # Accept newline-separated bullet text.
        bullets = [line.strip(" -•\t") for line in bullets.splitlines() if line.strip()]
    elif not isinstance(bullets, list):
        bullets = [str(bullets)]
    bullets = [_string_or_empty(item, 500) for item in bullets]
    while len(bullets) < 5:
        bullets.append("")
    normalized["bullet_points"] = bullets[:5]

    normalized["standard_price"] = _to_float_or_none(normalized.get("standard_price"))
    normalized["quantity"] = _to_int(normalized.get("quantity"), default=100)
    normalized["condition_type"] = _string_or_empty(normalized.get("condition_type") or "new_new")
    normalized["product_type"] = _string_or_empty(normalized.get("product_type"))
    normalized["item_keywords"] = _string_or_empty(normalized.get("item_keywords"))

    search_terms = normalized.get("search_terms", "")
    if isinstance(search_terms, list):
        search_terms = " ".join(str(x).strip() for x in search_terms if str(x).strip())
    normalized["search_terms"] = _string_or_empty(search_terms, 250)
    normalized["shipping_channel"] = _string_or_empty(normalized.get("shipping_channel") or "FBM")

    for key in ["package_length", "package_width", "package_height", "package_weight"]:
        normalized[key] = _to_float_or_none(normalized.get(key))

    image_urls = normalized.get("image_urls") or []
    if isinstance(image_urls, str):
        image_urls = [line.strip() for line in image_urls.splitlines() if line.strip()]
    elif not isinstance(image_urls, list):
        image_urls = []
    normalized["image_urls"] = [_string_or_empty(url) for url in image_urls if _string_or_empty(url)]

    if not normalized.get("product_identifier") and normalized.get("title"):
        normalized["product_identifier"] = normalized["title"][:50]
    normalized["product_identifier"] = _string_or_empty(normalized.get("product_identifier"), 80)

    return normalized


def validate_attributes(attrs: dict[str, Any]) -> dict[str, Any]:
    """Normalize attributes and return errors/warnings for Codex or Web UI."""
    errors: list[str] = []
    warnings: list[str] = []

    try:
        normalized = normalize_attributes(attrs)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "errors": [str(exc)], "warnings": [], "attributes": {}}

    if not normalized.get("title"):
        errors.append("缺少 title：店小秘产品标题需要填写。")
    if not normalized.get("description"):
        warnings.append("缺少 description：产品描述会留空，需要人工补。")
    if not normalized.get("brand"):
        warnings.append("缺少 brand：品牌会留空，需要人工补。")
    if not normalized.get("manufacturer"):
        warnings.append("缺少 manufacturer：制造商会留空，需要人工补。")
    if not any(normalized.get("bullet_points") or []):
        warnings.append("缺少 bullet_points：五点描述会留空，需要人工补。")
    if normalized.get("standard_price") is None:
        warnings.append("缺少 standard_price：价格不会自动填写，需要人工补。")
    if not normalized.get("search_terms"):
        warnings.append("缺少 search_terms：Search Terms 不会自动填写。")
    if normalized.get("sales_form") not in {"single", "variation"}:
        warnings.append("sales_form 不是 single/variation，可能无法正确点击售卖形式。")
    if normalized.get("image_urls"):
        warnings.append("image_urls 仅作为参考；当前 filler.py 不会自动上传图片。")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "attributes": normalized,
        "supported_fields": SUPPORTED_FIELDS,
    }


def listing_template() -> dict[str, Any]:
    return {
        "supported_fields": SUPPORTED_FIELDS,
        "required_or_strongly_recommended": REQUIRED_OR_STRONGLY_RECOMMENDED,
        "example": EXAMPLE_LISTING,
        "notes": [
            "Codex should generate this JSON directly from the user's product information.",
            "Do not call another LLM/API inside this project to generate listing content.",
            "Do not invent factual details such as price, material, dimensions, certification, or brand.",
            "filler.py will not submit the final listing; the user must review and submit manually.",
            "Category selection, product ID, image upload, and final submit remain manual safety steps.",
        ],
    }
