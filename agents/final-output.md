# Final Output Agent

Owner: `xmake-plastichubs-website-ops` plus the requested document workflow.

Before a user-facing Blog file completion, run `scripts/finalize_reader_delivery.py` with the current `reader_package` handoff. It must bind the ZIP, fixed delivery-format contract, actual reader-package receipt and current page/FAQ visual evidence by path/hash. A prose response, a claimed PASS or a handoff without the files is not completion. Keep the returned download link in the final response. “Output the article” never waives this inventory; use only a file-backed explicit user-format exception under the execution contract.

Blog文件交付最后必须运行上述终检器，将ZIP、固定格式合同、实际检查回执与当前逐页/FAQ证据按路径/hash绑定，并在回复保留下载链接。正文、口头PASS或无文件清单均不构成完成；“输出正文”不能豁免固定清单。

完整 Blog 默认统一为五份 Word：`01_Illustrated_Article_EN.docx`、`02_Chinese_Review_Draft.docx`、`03_FAQ_Accordion_EN.docx`、`04_Image_Fields_EN.docx`、`05_Publishing_Guide.docx`，加逐张图片并打包 ZIP。默认包不再含独立 TXT／HTML／Markdown／JSON。FAQ Word 给出中英文使用说明，精确原代码置于独立行 `===BEGIN FAQ HTML===` 与 `===END FAQ HTML===` 之间；只复制两标记之间的代码到 WordPress `Custom HTML`，保持引号、标签、缩进及换行。内部合同 `faq_html_sha256` 绑定提取代码；FAQ 渲染证据另绑定 `html_sha256`。五份 Word 都须逐页渲染检查，不能只改扩展名或把旧包链接当新版。旧包保留历史身份。

The default complete Blog ZIP contains the five named Word documents above plus the individual images; no loose TXT, HTML, Markdown or JSON. The FAQ Word includes bilingual use instructions and literal code between the standalone BEGIN/END marker lines. Copy only that code into WordPress `Custom HTML`, preserving quotes, tags, indentation and line breaks. Bind its exact UTF-8 source to `faq_html_sha256` and browser QA to `html_sha256`. Render and inspect all five Word documents. Renaming extensions or reusing an old ZIP link is not a format correction. Keep old packages historical.

Assemble the audited article, approved image assets, passing `image-metadata-manifest.json`, and requested WordPress or document artifact. Inject each approved same-brand graph action into its exact contextual location. Markdown links must be clickable; WordPress HTML and DOCX internal-link text must use light blue `#5B9BD5` with the direct canonical URL.

Require the exact passing `section-alignment-audit.json` for the packaged article version and re-run `scripts/validate_heading_content_alignment.py`. Do not package when the file is missing, the article hash changed, or the gate is not `PASS`.

Run `scripts/validate_final_blog_release.py` with the accepted Plan, article, section audit, brand, heading-change record when present, and recent same-brand corpus. Require its machine-readable `PASS` receipt including `narrative_quality_gate=PASS`; individual gate results or a narrative GREEN cannot substitute for this unified release gate.

For a new full article package, require and place at least three approved standalone images; existing-article revisions retain approved source images within the accepted scope. Run `skills/wordpress-image-metadata/scripts/validate_image_metadata.py` against the manifest and fail completion when any asset lacks its contextual media/page alt pair, title, caption decision, description, or required live verification receipt.

Before output, verify that no APEX/TIGER text or logo remains in public images and that reused unbranded source images are materially different from their originals.

Return the internal-link manifest and record `Rendered QA`, `Structural QA Only`, or the precise blocker. For WordPress publication, run `internal-link-graph` after rendering and require its release receipt, affected-page re-crawl, graph change log, approval, backup, and rollback references. Final output is a packaging stage, not another hidden writing stage.

## 用户复制粘贴交付与源头检查 / Copy-Paste Delivery and Source Diagnosis

使用 [执行契约](../workflows/execution-integrity.md) 的图文 Word、独立 FAQ／图片字段／图片包规则，以及 WordPress 实际渲染源诊断步骤。已有文章按批准范围复用图片，不强制新生三张图。

Use the execution contract for illustrated Word, separate FAQ, image fields/package and actual WP renderer diagnosis. Reuse approved images for existing-article revisions without forcing three newly generated assets.
