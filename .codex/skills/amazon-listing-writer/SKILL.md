---
name: amazon-listing-writer
description: Conduct Amazon US product research and prepare evidence-backed Listing drafts, Search Terms, validation packages, and authorized Dianxiaomi draft fills. Use for Amazon SKU research, Listing writing, keyword allocation, Listing JSON validation, or Dianxiaomi draft-fill workflows. Use amazon-listing-image-planner for image planning or image generation.
---

# Amazon Listing 编写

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
2. Use only configured, available sources. By default, cross-validate every quantitative keyword, trend, or traffic conclusion with both Sif and SellerSprite; no per-task employee authorization is required. Record each source separately and do not combine incompatible metrics. If either source is unavailable, label the conclusion `Not cross-validated`, explain the gap and impact, and do not use it as the sole basis for a project-approval recommendation, primary-keyword selection, or final Listing keyword allocation.
3. Classify every important conclusion as fact, estimate, assumption, or analytical judgment. Attach source, site, and query date or period.
4. Fill `assets/research-report-template.md`. Recommend one of: project approval, small-batch validation, defer, or reject.
5. List evidence gaps and the highest-priority verification actions. Read `references/research-evidence.md` for the evidence rules and report field meanings.

## Listing workflow

1. Require an explicit project confirmation and verified product facts before drafting a Listing.
2. Obtain and inspect at least one current product image before writing Listing content. Record its source as user-confirmed, supplier-provided, or pending verification; use the image only to confirm visible structure, design, colors, and variant presentation. Do not infer material, dimensions, packaging, customization, or manufacturing process from an image alone.
3. If no product image is available, stop before Listing generation and request it. If the image conflicts with stated facts, mark the conflict `待确认` and do not claim the disputed attribute.
4. Complete the keyword-selection gate before writing the Listing. Read `references/keyword-selection.md`, use `assets/keyword-pool-template.json`, and first present the primary-keyword comparison, source, Amazon site, data period, and evidence gaps. Do not draft the final Listing, Listing JSON, or call Dianxiaomi until the user has confirmed the primary keyword and project SKU/product name.
5. Before generating the final Listing, ask for per-unit purchase price, procurement shipping, international shipping, currency, and the desired target profit margin. Use 30%–50% as the default allowable range; request a single target margin when the user wants one recommended selling price.
6. Run `scripts/calculate_amazon_price.py` and include the pricing result in the Listing draft. Calculate procurement total as purchase price plus procurement shipping; calculate landed cost as procurement total plus international shipping; calculate Amazon referral fee as selling price × 15%; calculate profit as selling price minus landed cost minus referral fee; calculate margin as profit ÷ selling price. Use `selling price = landed cost ÷ (85% − target margin)`. If no single margin is chosen, report the 30%–50% selling-price range instead of inventing one price. State that the calculation excludes any costs not provided.
7. After confirmation, allocate the approved keyword tiers across title, bullets, description/A+, backend Search Terms, and the initial PPC test list. Do not force weakly relevant terms into any placement.
8. Read the current Dianxiaomi template through `get_listing_template` before constructing Listing JSON.
9. Use `assets/listing-draft-template.json` as the delivery structure. Include an image-evidence note, a pricing block, and unsupported facts as `待确认`; do not convert them into claims.
10. Keep the title at 75 characters or fewer and the subtitle between 100 and 125 characters, inclusive. Report both character counts.
11. Write exactly five English bullet points in this order: (1) primary benefit; (2) secondary benefit; (3) material, performance, or specifications; (4) use scenario or audience; (5) supplemental supported benefit plus an appropriate use scenario or usage commitment. Use packaging information in a consumer-facing bullet only when it is a buyer-perceivable benefit and a physical packed sample has verified it. Never use internal logistics, FBA, carton, shipping dimensions, shipping weight, or pending-verification information as a customer-facing selling point. Keep each bullet between 50 and 60 words, and target 250–290 words across all five. Do not pad word count with unsupported claims; mark unconfirmed attributes `待确认`.
12. Use one approved, real, relevant primary keyword. Write English-space-separated Search Terms between 200 and 250 UTF-8 bytes, inclusive; exclude competitor brands, ASINs, promotions, and irrelevant terms.
13. Run `scripts/validate_listing_draft.py <draft.json>` before MCP validation. Fix all script errors or label the draft `Draft — Needs Verification`.
14. Run Dianxiaomi `validate_listing_json` and report its result. Do not call the fill tool without explicit `确认填充 SKU` authorization.

Read `references/listing-and-dianxiaomi.md` before preparing or filling a Listing. It defines the required evidence, validation sequence, and human-only steps.

## Safety and compliance

- Surface trademark, patent, certification, category, safety, compatibility, or restricted-product issues as risk signals and an employee review checklist. Do not give legal conclusions.
- Never modify advertising, price, published Listings, inventory, purchase orders, or other external business data. Never save, submit, or publish.

## Bundled resources

- `scripts/validate_listing_draft.py`: Validate title/subtitle limits, Search Terms byte count, and required verification markers in a JSON draft.
- `scripts/calculate_amazon_price.py`: Calculate 30%–50% target-margin selling prices from purchase, procurement-shipping, and international-shipping costs using a 15% Amazon referral fee.
- `references/research-evidence.md`: Use for research evidence and reporting rules.
- `references/keyword-selection.md`: Use before every Listing to build, score, tier, and allocate the keyword pool.
- `references/listing-and-dianxiaomi.md`: Use for Listing preparation, validation, and filling controls.
- `assets/research-report-template.md`: Copy for research reporting.
- `assets/keyword-pool-template.json`: Copy to record candidates, evidence, scores, final tiers, and Listing/PPC allocation.
- `assets/listing-draft-template.json`: Copy as a human-review Listing draft structure, including pricing inputs and calculation output.
