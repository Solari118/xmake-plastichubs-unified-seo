---
name: wordpress-image-metadata
description: Prepare, validate, and verify accessible SEO-ready WordPress image metadata for XMAKE or PlasticHubs. Use after article-linked image generation, when packaging images for manual Media Library upload, or whenever Website Ops, Elementor, or WordPress Engineering uploads or replaces a page image. Produce contextual alt text, a human-readable title, an explicit caption decision, a media description, a stable filename recommendation, and a machine-readable manifest; in live-upload mode, verify both the WordPress media record and rendered page HTML.
---

# WordPress Image Metadata

## Owned Job

Create context-aware metadata for every new or replaced WordPress image and prove that the intended values reached the correct layer. Do not generate or retouch the image itself.

At activation, report `Route: WordPress Image Metadata > wordpress-image-metadata | Mode: [manual-package|live-upload] | Deliverable: [manifest/verified upload]` in one concise bilingual line.

## Required Reference

Read [Field Standard](references/field-standard.md) before writing metadata. Use [Manifest Schema](references/image-metadata-manifest.schema.json) as the output contract.

## Input Contract

Require the selected brand, page type/title, intended page section, image file or visible image, image purpose, and whether the image is informative, decorative, functional, complex, text-bearing, or a group. Inspect the pixels when available. Never infer visible content from the filename alone.

Keep these layers separate:

- `media_default_alt`: reusable WordPress Media Library default.
- `page_instance_alt`: contextual alt for this page instance; it may differ from the media default.

## Mode Selection

### `manual-package`

Use when the user will upload images manually.

1. Inspect each final image and its intended section.
2. Classify its purpose.
3. Produce filename, `media_default_alt`, `page_instance_alt`, title, caption, caption policy/reason, description, placement, and purpose.
4. Give a compact WordPress field table for each image.
5. Write `image-metadata-manifest.json` and run:

   `python scripts/validate_image_metadata.py <manifest>`

6. Hand the passing manifest and asset files to Final Output. Do not claim WordPress or rendered-page verification.

### `live-upload`

Use when an approved Website Ops or WordPress task uploads or replaces an image.

1. Prepare and validate the manifest before mutation.
2. Stop at `WAITING_FOR_LIVE_CHANGE_APPROVAL` unless the live change is explicitly authorized for the current task.
3. Upload through the approved WordPress path. For REST, create or update `/wp/v2/media` with `alt_text`, `title`, `caption`, and `description`.
4. Read the media object back and compare all four stored fields with `wordpress_payload`.
5. Insert or replace the image in the approved page instance. Apply `page_instance_alt` at block/widget/page level when it differs from the media default.
6. Fetch or inspect the rendered page and verify a normal `<img src>` plus the exact effective `<img alt>`. Verify `<figcaption>` is present only for `caption_policy=visible` and absent for `caption_policy=hidden`.
7. Record media ID, page ID, source URL, field checks, rendered checks, and final status in `upload_receipt`.
8. Re-run the validator. Completion requires `upload_receipt.status=PASS` for every asset.

## Hard Rules

- Write a concise, useful alt sentence for informative images; describe the action or destination for functional images; use `alt=""` for purely decorative images.
- Describe only visible content and the image's contextual purpose. Do not keyword-stuff, force a brand term, or repeat the same alt across assets.
- Do not impose an invented Google character limit. Prefer the shortest wording that preserves the essential meaning; the validator warns, but does not fail, when alt text is unusually long.
- Use a human-readable title, not a raw filename or hyphenated slug.
- Set `caption_policy` explicitly. Use a visible caption only when it helps readers and the approved design includes it; otherwise keep caption empty and hidden.
- Use description for internal asset context, provenance-safe purpose, and page/section intent. Do not claim that an unrendered Media Library description directly improves ranking.
- Recommend lowercase descriptive hyphenated filenames for new assets. Do not rename an existing live URL solely for a minor filename improvement.
- Use one stable image URL for the same asset. Do not place indexable content only in CSS background images.
- Keep public metadata isolated to the selected brand and exclude private source paths, supplier identities, competitor notes, and unsupported claims.
- Treat a saved Media Library record as incomplete evidence. Live mode passes only after rendered HTML verification.

## Output Contract

Return:

1. `image-metadata-manifest.json` conforming to the bundled schema.
2. A per-image field table containing filename, alt, title, caption decision, and description.
3. The validator result.
4. In live mode, a verification receipt with WordPress media/page IDs and rendered checks.
5. A truthful terminal state: `PHASE_COMPLETED`, `COMPLETED`, `WAITING_FOR_LIVE_CHANGE_APPROVAL`, or `BLOCKED`.

## 统一集团营销政策 / Shared Group Marketing Policy

执行 `../../policies/group-marketing-policy.md` 和 `../../config/group-marketing-policy.json`；不再采用公开品牌隔离或逐篇原始证明门禁。保留当前页面归属、技术卖点、已批准集团能力与资质的直接继承及转化入口；不得另设持有人核对门槛。

Apply the shared group policy and capability register. Public brand isolation and per-article raw-proof requirements are retired; preserve page ownership, approved technical selling points, direct inheritance of approved group capabilities and credentials, and conversion paths without a separate holder check.
