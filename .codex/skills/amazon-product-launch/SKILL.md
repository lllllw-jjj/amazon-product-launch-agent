---
name: amazon-product-launch
description: Conduct Amazon US product opportunity research, prepare evidence-backed listing drafts, validate listing constraints, and fill Dianxiaomi drafts only after explicit authorization. Use for Amazon new-product research, SKU project decisions, listing preparation, Search Terms checks, listing JSON validation, or Dianxiaomi draft-fill workflows.
---

# Amazon Product Launch

Use this skill for Amazon US by default. Treat the user-confirmed product facts as the only source of product claims. Treat market and competitor data as research signals, never as product facts.

## Select the delivery stage

| User confirmation | Allowed delivery | Prohibited action |
| --- | --- | --- |
| No explicit `立项 SKU` or product name | Research report and recommendation | Final Listing or Dianxiaomi fill |
| Explicit `立项 SKU` or product name | Listing draft and validation package | Dianxiaomi fill without fill confirmation |
| Explicit `确认填充 SKU` | Dianxiaomi draft fill, then field/error/todo report | Save, submit, publish, or category/product-ID/image-final-review actions |

If confirmation is ambiguous, stop at the earlier stage and state the exact confirmation required.

## Research workflow

1. Establish the target: Amazon site, product concept, target user, constraints, and unknown product facts. Default the site to Amazon US if it is not given.
2. Use only available, authorized sources. Use Sif for keywords, trends, and traffic signals. Use SellerSprite only with explicit employee authorization. Do not combine incompatible source metrics.
3. Classify every important conclusion as fact, estimate, assumption, or analytical judgment. Attach source, site, and query date or period.
4. Fill `assets/research-report-template.md`. Recommend one of: project approval, small-batch validation, defer, or reject.
5. List evidence gaps and the highest-priority verification actions. Read `references/research-evidence.md` for the evidence rules and report field meanings.

## Listing workflow

1. Require an explicit project confirmation and verified product facts before drafting a Listing.
2. Read the current Dianxiaomi template through `get_listing_template` before constructing Listing JSON.
3. Use `assets/listing-draft-template.json` as the delivery structure. Mark unsupported facts as `待确认`; do not convert them into claims.
4. Keep the title at 75 characters or fewer and the subtitle at 125 characters or fewer. Report both character counts.
5. Use one real, relevant primary keyword. Write English-space-separated Search Terms no longer than 250 UTF-8 bytes; exclude competitor brands, ASINs, promotions, and irrelevant terms.
6. Run `scripts/validate_listing_draft.py <draft.json>` before MCP validation. Fix all script errors or label the draft `Draft — Needs Verification`.
7. Run Dianxiaomi `validate_listing_json` and report its result. Do not call the fill tool without explicit `确认填充 SKU` authorization.

Read `references/listing-and-dianxiaomi.md` before preparing or filling a Listing. It defines the required evidence, validation sequence, and human-only steps.

## Images and compliance

- Base the main image only on verified product materials. Use generated images solely for secondary-image concepts, lifestyle compositions, or infographic plans.
- Surface trademark, patent, certification, category, safety, compatibility, or restricted-product issues as risk signals and an employee review checklist. Do not give legal conclusions.
- Never modify advertising, price, published Listings, inventory, purchase orders, or other external business data. Never save, submit, or publish.

## Bundled resources

- `scripts/validate_listing_draft.py`: Validate title/subtitle limits, Search Terms byte count, and required verification markers in a JSON draft.
- `references/research-evidence.md`: Use for research evidence and reporting rules.
- `references/listing-and-dianxiaomi.md`: Use for Listing preparation, validation, and filling controls.
- `assets/research-report-template.md`: Copy for research reporting.
- `assets/listing-draft-template.json`: Copy as a human-review Listing draft structure.
