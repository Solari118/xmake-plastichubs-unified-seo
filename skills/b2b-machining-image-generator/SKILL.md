---
name: b2b-machining-image-generator
description: Diagnose manufacturing content, retouch user-provided factory and machining photographs, research visual references when needed, design technical illustration concepts, write brand-controlled English prompts, and generate standalone B2B industrial images for CNC machining, molding, tooling, materials, finishing, defects, and process explanations. Use for factory-environment cleanup, industrial photo enhancement, article illustrations, process or failure comparisons, cutaways, exploded views, and direct machining-image generation. Do not use for precision engineering drawings, tolerance-certified diagrams, generic marketing art, logos, or unrelated image editing.
metadata:
  owner: Lostk
  lifecycle_stage: production
  maturity_tier: production
  review_cadence: monthly
---

# B2B Machining Image Generator

## Route

Own visual strategy and image generation for technical B2B manufacturing content. Reply bilingually, Chinese first and English second; keep generation prompts in English. Never present generated output as an engineering drawing or manufacturability evidence.

## Modes

### Direct image mode

When the user says `直接生成图片`, `directly generate image`, or an equivalent explicit command:

Skip diagnosis and options. Build the closed RD prompt and submit one image call within 90 seconds after the input is accessible. For an edit, use the uploaded image as the authoritative target and do not search for references unless the user asks for a specific external style. Add nothing after a successful generation.

### Normal mode

The three-option/selection exchange applies to a standalone concept request. In an already approved full-article pipeline, select the storyboard from the audited article and continue through generation without asking the user to choose an option for every image, unless a genuine brand or factual decision is missing.

1. Prefer one coherent panoramic, comparison, cutaway, or process illustration over redundant one-paragraph-one-image plans.
2. Assess feasibility. If unsuitable, recommend a verified real diagram, chart, or photo and give two search keywords.
3. If suitable, give exactly three materially different options: `[Visual Angle] — [Composition] — Advantage: [one sentence]`.
4. After selection, research references, emit the final English prompt, and call the image tool.

## Execution Rules

- Read [Industrial Visual Protocol](references/industrial-visual-protocol.md) once per task before concepting or generation; do not reread it in later turns of the same task.
- When using the registered APEX/TIGER/factory image libraries, read `../../policies/private-resource-policy.md`. Replace every visible APEX/TIGER mark—including clothing, signage, equipment, packaging, labels, screens, reflections, and watermarks—with the selected brand's approved XMAKE or PlasticHubs logo/wordmark.
- Even when no source mark is visible, make a material visual edit so the deliverable is not pixel-identical. Preserve engineering geometry and numeric meaning; filename changes, recompression, or metadata edits do not qualify.
- For a full article pipeline, produce at least three standalone, section-mapped images for every article. Three is a floor, never a default target or cap. Determine the actual count from article length, material/process diversity, section jobs, and reference-media logic; add a fourth or further asset when it explains a distinct reader decision. Record why each image and its placement are needed.
- Before generation, make one article-level storyboard. For each asset record the reader question, section, dominant scene type, shot scale, visible action, application context, art direction, and its difference from every other asset. Choose varied scenes when the article supports them: machine actively cutting plastic, tool/chip/feature close-up, stock and workholding, a part installed in a robot/medical-device enclosure/drone or other end product, failure comparison, and inspection. Two assets with the same dominant scene and reader job require a specific justification or consolidation. A row of isolated parts with different materials or backgrounds is still one scene type.
- Match art direction to the reader job. Industrial photography, credible workshop documentary, detailed technical illustration, and restrained editorial humor are eligible; do not force every image into white-background studio product photography. Humor must not obscure the engineering point. Application scenes are conceptual unless verified; never imply a real customer, regulatory clearance, certified medical use, measured performance, or an exact material grade from generated pixels.
- For PlasticHubs material and process Blogs, prefer physically grounded views of real stock, machined parts, tools, workholding, inspection, or application scenes. Do not use a text-and-arrow-only two-dimensional flowchart, sparse labeled cards, or a decorative diagram as an article image. If sequence logic matters, show the physical parts or operations doing the work, with only minimal supporting labels. Apply this rule to future images and any user-rejected asset in an active package.
- Hand every approved article asset to `wordpress-image-metadata` with the visible subject/action, technical context, purpose, page section, placement, decorative status, and final filename. Image generation does not own or skip the WordPress metadata gate.
- Search images when available, but never claim whole-web coverage. Combine geometry, material, viewpoint, and diagram patterns from multiple sources without copying one source or artist style.
- Generate each asset independently with one image call. No collage, montage, contact sheet, or unrelated grid; a coherent technical comparison is allowed.
- If generation is unavailable, return the verified English prompt and state the capability gap.

## Runtime Guardrails

- Submit exactly one `image_gen__imagegen` call per asset at a time.
- Limit one image call to eight minutes of total waiting. Terminate its asynchronous execution cell after that limit and report a timeout.
- After `network error`, `/images/edits`, or `/images/generations` failure, retry the same asset no more than once. Stop after the second failure.
- Never expand a failed online edit into browser control, CLI calls, compression experiments, background regeneration, local painting, masking/compositing, or PowerShell retouching unless the user explicitly authorizes that specific fallback.
- Treat complaints about latency as feedback, not cancellation. Stop only on an explicit cancellation instruction.
- Report the attempt count, elapsed time, and original error after final failure. Do not continue probing with more tools.

## Output Gate

Before generation, apply [Quality Checklist](evals/quality-checklist.md). For article-linked work, the gate fails if fewer than three approved standalone assets or placements are present, or if the storyboard repeats a dominant scene without an article-specific reason. After generation, inspect the completed set as a sequence and replace or consolidate assets that teach the same thing. Hand the complete asset records to `wordpress-image-metadata`; Final Output cannot consume image files alone. Technical accuracy and visual truthfulness outrank decoration.

## 统一集团营销政策 / Shared Group Marketing Policy

执行 `../../policies/group-marketing-policy.md` 和 `../../config/group-marketing-policy.json`；不再采用公开品牌隔离或逐篇原始证明门禁。保留当前页面归属、技术卖点、已批准集团能力与资质的直接继承及转化入口；不得另设持有人核对门槛。

Apply the shared group policy and capability register. Public brand isolation and per-article raw-proof requirements are retired; preserve page ownership, approved technical selling points, direct inheritance of approved group capabilities and credentials, and conversion paths without a separate holder check.


### Beginner visual coverage and review preview / 零基础图解覆盖与审核预览

每个 H2 都要审核 REQUIRED/OPTIONAL/NOT_NEEDED，记录读者问题、当前正文引用、理由和对应实际图片。隐藏机构、剖面或过程顺序难以仅用文字理解时标 REQUIRED，并在相关段落放置解释性图；三张只是下限，不能用三张产品照代替所需的机理图，也不为数量插装饰图。Info 和独立 Audit 先判断理解缺口，再由 Image 补图。

Assess every H2 as REQUIRED/OPTIONAL/NOT_NEEDED, recording its reader question, exact current quote, reason and actual image mapping. Mark hidden mechanisms, cutaways or sequences REQUIRED when prose alone is unclear; place an explanatory visual next to the relevant passage. Three is a floor, not a target or cap. Product photos do not waive needed mechanism diagrams; avoid decorative filler. Info and independent Audit identify comprehension gaps before Image resolves them.

reader-delivery-20261028-2 强制绑定 article_source 与 visual_coverage:{path,sha256}。coverage 含 status=PASS、article_sha256 及 sections:[{heading,need,reader_question,quote,reason,images:[实际文件名]}]；覆盖当前全部 H2，REQUIRED 不能为空图或指向包外文件。语义准确性仍需实际独立审核，状态标签不证明图解讲对了。

The v2 handoff binds article_source and the hashed visual_coverage file above. Cover every current H2 and resolve each REQUIRED row to packaged image filenames. Semantic correctness still needs the actual independent review; status tags cannot certify what an image teaches.

最终回复必须交可打开的当前审核预览。reader_package.review_preview 含 status=READY_FOR_USER_REVIEW（或实际已审核状态）、url、article_sha256、archive_sha256、file 与 screenshot 两个 proof；缺少预览或引用旧包时不能宣称文件交付完成。预览可用不等于用户已看过或批准上线；线上发布仍按真实用户批准执行。旧 v1 凭据保留历史身份，不自动升级。

Return an openable current review preview. The review_preview record binds its URL, article/package hashes, file and screenshot proofs. A missing preview or one tied to an old package blocks completion. Preview readiness is distinct from user review and publishing approval. Retain old v1 receipts as historical records.
