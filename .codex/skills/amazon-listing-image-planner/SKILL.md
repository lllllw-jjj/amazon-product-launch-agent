---
name: amazon-listing-image-planner
description: Plan, generate, validate, or revise a fixed seven-image Amazon US Listing set from confirmed product facts and assets. Use for Listing image plans, main or secondary image briefs, dimensions, lifestyle scenes, customization examples, backing options, image copy, image consistency, and 1600 × 1600 delivery checks.
---

# Amazon Listing Image Planner

Use this skill with the system `imagegen` skill. Treat user-confirmed product facts as the only source for product appearance, dimensions, variants, copy, and claims.

## Fixed delivery standard

- Deliver exactly seven images, numbered 1–7, at **1600 × 1600 px**.
- Use this fixed sequence. Do not replace, reorder, or omit a slot without the user's explicit instruction:

| No. | Image type | Required focus |
|---|---|---|
| 1 | Main image | Product on pure white; no overlay text, badges, or props. |
| 2 | Customization | Supported names, job titles, logos, colors, or other confirmed options. |
| 3 | Dimensions | Only dimensions from the canonical visual-facts file. |
| 4 | Product detail | Confirmed material, finish, or construction detail. |
| 5 | Usage scene | Confirmed customer or work scenario. |
| 6 | Backing/options | Confirmed attachment or configuration choices. |
| 7 | Ordering/usage | Confirmed customization or usage information. |

- Use concise English copy for Images 2–7. Focus on usage scenes, product details, and customization options. Render approved copy directly in the initial image generation; do not reserve empty text panels or defer copy placement unless the user explicitly requests a text-free layout. Use no Chinese unless the user explicitly asks for it.
- Image 1 must not have overlay copy. Physical product engraving is allowed only when it is a confirmed customizable example.
- Default Images 2–7 to two or more purposeful sub-images. A user may explicitly request a single-product or single-scene composition; record that exception in the plan.

## Canonical product visual facts

Before planning or generating, create or update one `product_visual_facts.json` from `templates/product_visual_facts_template.json`. It is the sole source for dimensions, colors, supported options, and approved copy.

- Never put a measurement in a prompt or image plan unless it exists in this file.
- On a correction, update the value, increase `fact_version`, and mark earlier images using the old value `obsolete`. Do not reuse an obsolete image.
- Load this file before every new image or revision. Do not infer missing values from photos, marketplace data, or earlier prompts.
- Use `scripts/validate_listing_images.py` before delivery. It verifies the seven fixed slots, fact-version match, dimension values, and 1600 × 1600 PNG output.

## Generation preflight

The image type, count, and output size are already fixed. Ask only for facts that remain necessary and unknown:

1. Product visual facts and variants; real asset(s) when available.
2. Exact customer-facing content when the user wants specific wording, logo, name, or job title.
3. Permission to create an AI main-image render when no real product photo is available.

If the user did not specify example English engraving, use an obviously generic placeholder such as `YOUR COMPANY` and `EMMA TAYLOR`; never use a real brand or competitor mark.

## Main-image and product-lock rules

- Use a pure white RGB 255,255,255 background for Image 1. Do not use text, watermarks, borders, promotions, packaging, people, or unrelated props.
- Prefer a real product photo. An AI render is permitted only with user permission and confirmed visual facts; mark it `ai_render_manual_review` in the manifest.
- Do not invent or alter unconfirmed materials, colors, proportions, backs, accessories, packaging, safety claims, or readable product text.
- Use a real reference asset for reverse sides, attachments, and configuration differences whenever one exists.

## Variant and text lock

- Create one approved master design for a color or layout family.
- Generate a color variant by editing that master. Change only the requested variable (for example silver → gold); lock font, wording, icon, spacing, product position, and canvas layout.
- Put every intended string in the plan's `english_copy_exact` array and quote it verbatim in the prompt.
- Inspect every result for text accuracy, Chinese characters, product count, variant mapping, and unintended logos. Regenerate when any item differs.

## Image size and artifact delivery

- Begin every Listing prompt with `Image size: 1600 × 1600, square composition.`
- Include each image's approved `english_copy_exact` strings verbatim in its initial generation prompt. Inspect the result for text accuracy and regenerate if text is missing, altered, or misplaced.
- Verify the actual pixel dimensions after generation. If a source is not square, extend or crop its canvas without distorting the product, then resample to 1600 × 1600. Never stretch a non-square image into a square.
- Copy final assets into the project workspace. Keep source and final filenames versioned; do not overwrite a prior accepted image.

## Plan and validation

Create a plan from `templates/image_plan_template.json`, then create a delivery manifest from `templates/image_manifest_template.json`.

For each image record: `image_no`, `image_type`, `fact_version`, `english_copy_exact`, `facts_shown`, `generation_method`, `required_assets`, `negative_constraints`, and output path. For Image 3, include `dimension_values_cm` copied exactly from the canonical facts file.

Run:

```powershell
python .codex/skills/amazon-listing-image-planner/scripts/validate_listing_images.py <product_visual_facts.json> <image_manifest.json>
```

The validator does not replace visual inspection. Inspect product identity, text, logos, and scene fit before handoff.
