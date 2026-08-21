#!/usr/bin/env python3
"""Validate a fixed seven-image Listing manifest against canonical visual facts."""
import json
import struct
import sys
from pathlib import Path

EXPECTED_TYPES = [
    "Main Image", "Customization", "Dimensions", "Product Detail",
    "Usage Scene", "Backing/Options", "Ordering/Usage",
]


def load_json(path):
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle)


def png_size(path):
    with Path(path).open("rb") as handle:
        header = handle.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError("not a PNG")
    return struct.unpack(">II", header[16:24])


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Usage: validate_listing_images.py <product_visual_facts.json> <image_manifest.json>")
    facts_path, manifest_path = map(Path, sys.argv[1:])
    facts = load_json(facts_path)
    manifest = load_json(manifest_path)
    errors = []

    if manifest.get("sku") != facts.get("sku"):
        errors.append("SKU does not match canonical visual facts")
    if manifest.get("fact_version") != facts.get("fact_version"):
        errors.append("fact_version does not match canonical visual facts")

    images = manifest.get("images", [])
    if len(images) != 7:
        errors.append("manifest must contain exactly seven images")
    for expected_no, expected_type in enumerate(EXPECTED_TYPES, start=1):
        image = next((item for item in images if item.get("image_no") == expected_no), None)
        if image is None:
            errors.append(f"missing image {expected_no}")
            continue
        if image.get("image_type") != expected_type:
            errors.append(f"image {expected_no} must use type '{expected_type}'")
        if image.get("canvas_px") != [1600, 1600]:
            errors.append(f"image {expected_no} canvas_px must be [1600, 1600]")
        if expected_no == 1 and image.get("overlay_text"):
            errors.append("main image must not contain overlay_text")
        if expected_no == 3:
            for key, value in image.get("dimension_values_cm", {}).items():
                if value is not None and value != facts.get("dimensions_cm", {}).get(key):
                    errors.append(f"image 3 {key} does not match canonical dimensions")
        output_path = image.get("output_path")
        if output_path:
            path = Path(output_path)
            if not path.exists():
                errors.append(f"image {expected_no} output_path does not exist")
            else:
                try:
                    if png_size(path) != (1600, 1600):
                        errors.append(f"image {expected_no} PNG is not 1600 × 1600")
                except ValueError as exc:
                    errors.append(f"image {expected_no} output invalid: {exc}")

    if errors:
        print("Validation failed:")
        for error in errors:
            print(f"- {error}")
        raise SystemExit(1)
    print("Listing image manifest is valid.")


if __name__ == "__main__":
    main()
