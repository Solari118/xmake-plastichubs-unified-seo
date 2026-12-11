---
name: xmake-plastichubs-website-ops
description: Produce and package XMAKE or PlasticHubs website pages with group-brand messaging, technical claim control, page-type templates, WordPress-ready blocks, and approved-content publishing metadata. Use for service, surface-finishing, material, industry, solution, hub, FAQ, and approved-draft packaging tasks. Do not use for SEO/GEO content planning, first-draft editorial blog writing, or final content quality audits.
---

# XMAKE/PlasticHubs Website Operations

完整 Blog 默认统一为五份 Word：`01_Illustrated_Article_EN.docx`、`02_Chinese_Review_Draft.docx`、`03_FAQ_Accordion_EN.docx`、`04_Image_Fields_EN.docx`、`05_Publishing_Guide.docx`，加逐张图片并打包 ZIP。默认包不再含独立 TXT／HTML／Markdown／JSON。FAQ Word 给出中英文使用说明，精确原代码置于独立行 `===BEGIN FAQ HTML===` 与 `===END FAQ HTML===` 之间；只复制两标记之间的代码到 WordPress `Custom HTML`，保持引号、标签、缩进及换行。内部合同 `faq_html_sha256` 绑定提取代码；FAQ 渲染证据另绑定 `html_sha256`。五份 Word 都须逐页渲染检查，不能只改扩展名或把旧包链接当新版。旧包保留历史身份。

The default complete Blog ZIP contains the five named Word documents above plus the individual images; no loose TXT, HTML, Markdown or JSON. The FAQ Word includes bilingual use instructions and literal code between the standalone BEGIN/END marker lines. Copy only that code into WordPress `Custom HTML`, preserving quotes, tags, indentation and line breaks. Bind its exact UTF-8 source to `faq_html_sha256` and browser QA to `html_sha256`. Render and inspect all five Word documents. Renaming extensions or reusing an old ZIP link is not a format correction. Keep old packages historical.

## Owned Job

Create buyer-facing operational website pages and package approved content for publishing. Strategy briefs belong to the planner; editorial blog drafts belong to the Info writer; final quality verdicts belong to the Audit reviewer.

At activation, report `Route: Website Ops > xmake-plastichubs-website-ops`, the output stage, and requested deliverable in one concise bilingual line.

## Workflow

1. Identify `BRAND`, page type, output stage, deliverable mode, preview format, and source pack.
2. Read [Manufacturing Claims Control](references/manufacturing-claims-control.md), [Delivery And Variation Framework](references/delivery-and-variation-framework.md), and [Internal Link Deployment](references/internal-link-deployment.md), then load only the relevant brand, process, technical, keyword, and template references.
3. Establish process facts and claim boundaries.
4. Create the requested operational page, or package an approved article without changing its editorial argument, selected structure/style, or module choices unless asked. For a Blog, run `../../scripts/validate_final_blog_release.py` with the accepted Plan, article, independent section audit, heading-change record when present, brand, and recent same-brand corpus. Require its machine-readable `PASS` receipt, including `narrative_quality_gate=PASS`; separate partial gate results or a narrative GREEN are insufficient.
5. Apply natural keyword/query coverage from [SEO Keyword Rules](references/seo-keyword-rules.md).
6. Route every new or replaced image through `wordpress-image-metadata`. For manual article delivery, require a passing `image-metadata-manifest.json`. For live Website Ops uploads, require current live-change approval, WordPress media-field read-back, and rendered `<img src>`/`<img alt>` plus caption verification.
7. Run the relevant checks. Do not issue the final cross-project publish verdict.

## Brand And Evidence Boundary

- Public copy must name only XMAKE or PlasticHubs, according to `BRAND`.
- Use the owner-approved group relationship and capability policy in `policies/group-marketing-policy.md`; relevant XMAKE/RapidDirect mentions and group-supported capabilities are allowed. Preserve the publishing brand's service focus and conversion destination.
- Keep PlasticHubs focused on plastic CNC machining and supported plastic processes.
- Ordinary XMAKE manufacturing, finishing, self-operated factory, owned-equipment, engineering, inspection, and supply-chain capability are project-approved defaults. Lack of independently searchable Chinese factory or supplier records does not invalidate ordinary capability language.
- Use exact machine counts, areas, addresses, lead times, tolerances, certifications, guarantees, and capacity only when supported by current task inputs, project files, or approved official sources.
- Do not disclose supplier identities, routing relationships, or confidential upstream providers.
- Keep third-party sources and URLs in a private ledger marked `Internal — Not for Publication`. Public copy defaults to same-brand internal links.
- Use the applicable values in the local capability register or owner-approved sources. Require a relevant source record for exact percentages, lead times, areas and equipment counts.

## Content Diversity And SEO

- Match structure to the page task. For `A vs B` content, keep both options visible under shared buyer criteria; do not package separate mini-guides that lose the comparison.
- Do not require exact-match keywords in a fixed list of positions.
- Use the primary topic naturally in page-defining elements when accurate; cover secondary terms, entities, questions, and buyer language where useful.
- Use a consequence-led opening and an answer-first decision aid for selection content.
- Use tables, FAQ, checklists, diagrams, and tools only when they improve the buyer's decision.
- For service and operational pages, use paragraph length and FAQ only when they improve the page task. For Blogs, preserve the approved reference-driven cadence and mandatory non-duplicate FAQ; do not impose a universal three-sentence paragraph cap or make the Blog FAQ optional during packaging.
- For batch or sibling pages, create a private variation plan before drafting: selected architecture, hero angle, first decision aid, evidence form, CTA placement, and modules to omit. Do not repeat the same architecture across consecutive pages unless the query requires it.
- Treat the surface-finishing template as a coverage library, not a fixed public outline. Each visible H2 must have a distinct buyer job.

## Output Stages

Blog完整文件交付必须以 `../../scripts/finalize_reader_delivery.py --run-dir <run> --handoff <run-relative-handoff.json> --receipt <receipt.json>` 收尾；它复开实际ZIP并绑定全部Word逐页检查及FAQ桌面/移动端、鼠标/键盘证据。失败时说明缺项并继续修正，不能退回聊天正文冒充交付，也不能把文件检查当SEO或上线通过。固定清单及例外边界见执行契约。

Complete Blog file delivery through the file-backed finalizer above. It reopens the ZIP and binds current Word-page and FAQ evidence. Repair failures; never substitute chat prose or present file QA as an SEO/live-release verdict. Use the execution contract for the inventory and explicit exceptions.

1. `Bilingual Review Draft`: Chinese first, English second.
2. `Paginated Preview`: create the requested preview format and inspect every page; a link alone is not visual QA.
3. `Publish-ready English`: only after review approval.
4. `WordPress-ready`: inject every approved internal link at its exact contextual location with the verified URL. Provide standard Markdown links and, when HTML is requested, use clickable `<a>` elements with `style="color:#5B9BD5;"`.
5. `Word-ready`: generate only after content approval; create real clickable hyperlink relationships, style internal-link text light blue `#5B9BD5`, and render/inspect fonts, punctuation, tables, headings, links, and page breaks.

Every full article package must contain at least three approved standalone images, each with contextual placement and a passing `wordpress-image-metadata` record. Three concepts, variants, or collage panels do not satisfy this gate.

Every final article package must include an internal-link manifest containing action ID, anchor, URL, source section/heading, query cluster, owner relationship, validation status, and injected output formats. A WordPress publication additionally requires a passing rendered-link release receipt from `internal-link-graph`; editor save or a suggestion list is not deployment proof.

For approved blog packaging, use [Blog Article Publishing Template](templates/blog-article-template.md). For service-page Markdown, run `scripts/validate_surface_page.py <page.md>` and resolve errors.

Review Markdown must be readable stacked text with no raw layout HTML. Persist user-requested display and wording corrections to the source artifact. If rendering is unavailable, report structural QA only and do not claim visual verification.

## Non-Goals

- Do not create the upstream SEO/GEO brief.
- Do not draft a new editorial blog article from only a topic and keyword.
- Do not perform the final weighted audit or traffic-light verdict.
- Use the owner-approved group relationship and capability policy in `policies/group-marketing-policy.md`; relevant XMAKE/RapidDirect mentions and group-supported capabilities are allowed. Preserve the publishing brand's service focus and conversion destination.

## 统一集团营销政策 / Shared Group Marketing Policy

执行 `../../policies/group-marketing-policy.md` 和 `../../config/group-marketing-policy.json`；不再采用公开品牌隔离或逐篇原始证明门禁。保留当前页面归属、技术卖点、已批准集团能力与资质的直接继承及转化入口；不得另设持有人核对门槛。

Apply the shared group policy and capability register. Public brand isolation and per-article raw-proof requirements are retired; preserve page ownership, approved technical selling points, direct inheritance of approved group capabilities and credentials, and conversion paths without a separate holder check.

## 用户复制粘贴交付与源头检查 / Copy-Paste Delivery and Source Diagnosis

使用 [执行契约](../../workflows/execution-integrity.md) 的图文 Word、独立 FAQ／图片字段／图片包规则，以及 WordPress 实际渲染源诊断步骤。已有文章按批准范围复用图片，不强制新生三张图。

Use the execution contract for illustrated Word, separate FAQ, image fields/package and actual WP renderer diagnosis. Reuse approved images for existing-article revisions without forcing three newly generated assets.

完整手动 Blog 审阅包必须先锁定 `../../workflows/execution-integrity.md` 的逐次交付格式契约，再生成文件；图片字段说明固定为逐张图片及其对应字段表的 `.docx`，不得以 `.txt` 替代。所有 Word 经逐页渲染后，运行 `../../scripts/validate_reader_package.py` 复核 ZIP 的精确成员、扩展名、哈希、图片与独立 FAQ。格式门禁失败时不得交付或宣称完成；正式 SEO 发布审核仍独立执行。

For a complete manual Blog review package, lock the per-run format contract before authoring. The image-field guide is a `.docx` with each image followed by its own fields table, never a TXT substitute. Render every Word page, then use `../../scripts/validate_reader_package.py` to verify exact ZIP contents, extensions, hashes, images, and the separate FAQ. A failed format gate blocks delivery; the formal SEO release audit remains separate.

交付前沿用已认可的 FAQ 卡片式「＋／－」折叠样式并检查渲染，不得只交裸 `<details>`。图片字段 Word 每张仅显示一个可发布的 `Alt text`（文章实例值）；内部媒体库默认 Alt 可留在机器清单。常规正文图源宽至少 1200 px，英文 Word 里保持纵横比并占可用栏宽 90–98%；源图尺寸合格不等于 Word 显示尺寸合格。仅在用户明确要求保留旧版布局时记录本次例外，不改变后续默认标准。

Before delivery, preserve the approved boxed plus/minus FAQ appearance and inspect its rendering; bare `<details>` tags are insufficient. The Word image guide shows one publishable `Alt text` per image (the article-instance value), while internal metadata may keep a media default. Ordinary body-image sources are at least 1200 px wide and display at 90–98% of the English Word text column with their aspect ratio preserved. Source resolution alone does not prove correct Word display size. Record a one-run preservation exception only when the user explicitly requests the old layout.


### Beginner visual coverage and review preview / 零基础图解覆盖与审核预览

每个 H2 都要审核 REQUIRED/OPTIONAL/NOT_NEEDED，记录读者问题、当前正文引用、理由和对应实际图片。隐藏机构、剖面或过程顺序难以仅用文字理解时标 REQUIRED，并在相关段落放置解释性图；三张只是下限，不能用三张产品照代替所需的机理图，也不为数量插装饰图。Info 和独立 Audit 先判断理解缺口，再由 Image 补图。

Assess every H2 as REQUIRED/OPTIONAL/NOT_NEEDED, recording its reader question, exact current quote, reason and actual image mapping. Mark hidden mechanisms, cutaways or sequences REQUIRED when prose alone is unclear; place an explanatory visual next to the relevant passage. Three is a floor, not a target or cap. Product photos do not waive needed mechanism diagrams; avoid decorative filler. Info and independent Audit identify comprehension gaps before Image resolves them.

reader-delivery-20261028-3 强制绑定 article_source 与 visual_coverage:{path,sha256}。coverage 含 status=PASS、article_sha256 及 sections:[{heading,need,reader_question,quote,reason,images:[实际文件名]}]；覆盖当前全部 H2，REQUIRED 不能为空图或指向包外文件。语义准确性仍需实际独立审核，状态标签不证明图解讲对了。

The v2 handoff binds article_source and the hashed visual_coverage file above. Cover every current H2 and resolve each REQUIRED row to packaged image filenames. Semantic correctness still needs the actual independent review; status tags cannot certify what an image teaches.

最终回复必须交可打开的当前审核预览。reader_package.review_preview 含 status=READY_FOR_USER_REVIEW（或实际已审核状态）、url、article_sha256、archive_sha256、file 与 screenshot 两个 proof；缺少预览或引用旧包时不能宣称文件交付完成。预览可用不等于用户已看过或批准上线；线上发布仍按真实用户批准执行。旧 v1 凭据保留历史身份，不自动升级。

Return an openable current review preview. The review_preview record binds its URL, article/package hashes, file and screenshot proofs. A missing preview or one tied to an old package blocks completion. Preview readiness is distinct from user review and publishing approval. Retain old v1 receipts as historical records.
