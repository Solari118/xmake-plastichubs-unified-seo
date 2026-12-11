# Runtime evidence contract / 运行证据契约

Owner: manufacturing-content-pipeline. Review cadence: after router changes and each real-run retrospective.

本修复扩展已有v9状态，不创建平行router。原产物不改写；缺失证明回到责任阶段。不为填表重做有效研究，也不将历史模拟结果当真实独立终审。
This extends v9 without a parallel router. Preserve old artifacts. Missing proof returns to its owning stage; never fabricate completion or rerun unchanged research just to fill fields.

阶段审核是加法：保留上游 Topic Audit，取得参考正文后另做 Reference Profile Audit，修订后另做 Content Audit。三者检查不同对象，不移动或替换原始选题审核，也不因同名任务复用而混淆记录。供稿、参考投喂与现有文章修订自动按已验证产物识别阶段，接入已有 router 的对应分支；仅重放受变更影响的后续阶段。

Stage reviews are additive: retain upstream Topic Audit, run a separate Reference Profile Audit after extracting references, then Content Audit after revision. They inspect different objects and never move or replace the original topic review. Use distinct task names and object bindings. Supplied drafts/references and existing-page edits enter the appropriate branch by verified artifacts; replay only affected downstream stages.

## State and final-release inputs / 状态及终审输入

writer state新增 plan_brief、execution_evidence、delivery_files 三个相对路径；image_manifest 指向具有资产hash的 visual-asset-manifest，不是visual brief。最终输入的 runtime_evidence 包含 image_manifest、metadata_manifest、execution_evidence、delivery_files。文件相对run根；article位于run/info。router、validate_final_blog_release.py 及 reference_pipeline.py release 三个公开入口都验证，不允许CLI绕过router。独立 release CLI 另需 runtime_evidence.plan_brief、section_audit、corpus 路径数组及适用的 heading_change_record；它调用同一个完整 final gate，不直接把阶段函数结果当交付完成。
Add relative paths plan_brief, execution_evidence and delivery_files. image_manifest names the hashed asset inventory, not the visual brief. Final runtime_evidence contains image_manifest, metadata_manifest, execution_evidence and delivery_files. Paths are relative to the run root; article resides under run/info. The router, validate_final_blog_release.py and reference_pipeline.py release all validate these dependencies. The standalone release CLI also requires plan_brief, section_audit, a corpus path list and any applicable heading_change_record; it calls the complete shared final gate rather than treating a phase result as delivery completion.

正式 v9 终验以独立审核原始结果中哈希绑定的 `originality` 回执为准。按该回执的 `corpus_snapshots` 顺序提供原始文件 SHA-256 一致的冻结对照稿，在一次原门禁执行中检查全部配对。终验回执须绑定正文、完整对照清单和配对结果。Router 重新计算后才验收。已有登记的冻结语料还须符合原登记清单。旧回执可供查阅，重新结案须满足当前终验。

V9 final acceptance uses the `originality` receipt bound by file hash in the existing independent review result. Supply the frozen peers in `corpus_snapshots` order with their original file SHA-256 values. Run the original gate once for all pairs. The final receipt binds the article, complete peer inventory and outcome, which the Router recomputes before acceptance. A previously enrolled corpus must also match its original manifest. Historical receipts remain readable and current acceptance requires the current final gate.

execution_evidence:
- article_hash: SHA256 of exact UTF-8 article.
- independent_review: writer_task_id, auditor_task_id, completion_record:{path,sha256}.
- completion record: origin=HOST_TASK_RESULT, task_id, status=COMPLETED, article_hash, input_scope=FROZEN_HANDOFF, raw_result:{path,sha256}.
- keywords: one record per PRIMARY_KEYWORD/SECONDARY_KEYWORDS, keyword, status=COVERED or JUSTIFIED_OMISSION, reason, quote for coverage.
- external_rules: one record per config/writer-external-rules.json semantic_checks id, quote, reason, decision.

协调器只从实际完成的工具结果生成completion record并保留raw result，不允许writer写一个不同ID冒充审核。文件验证不是密码学身份认证；宿主返回是信任边界。规则引用能验证定位，语义是否正确仍由独立审核判断。
The coordinator derives completion records only from actual host results, retaining the raw result. Writers must not invent reviewer IDs. File hashes do not authenticate identity; the host result is the trust boundary. Text matching verifies grounding, not semantic correctness.

delivery_files:
- inputs: [{path,sha256}], must bind current article and both manifests.
- publishing_metadata: {path,sha256}; primary/secondary keyword roles must match Plan; broader thematic terms use separate fields.
- formats: [{path,sha256,structural_qa}]. DOCX additionally requires visual_qa=PASS and visual_evidence:{path,sha256}.

图片使用现有WordPress元数据校验器并核验每张PNG/WebP hash、清单对应关系与位置/用途。Word未渲染仍可交付结构检查版，但不能无条件完成全部格式。原报告不能悄悄改为PASS。
Use the existing metadata validator plus image hash/inventory/placement checks. An unrendered Word file may be delivered as Structural QA Only, but cannot satisfy unconditional completion of all requested formats.

## Adoption and efficient continuation / 选词及高效续跑

本轮研究产出的选题设置adoption_origin=AGENT_RESEARCH；keyword_revision也触发新版candidate审核。外部用户自带明确采用的输入保持原插入路由。更改主词时重审候选；相同范围MOFU、CTA和继续授权继承。不要按模型猜测反复询问。
Mark researched adoptions AGENT_RESEARCH; keyword_revision also requires a current audited candidate. Explicit external user-supplied inputs retain their entry route. Recheck changed keyword decisions while retaining valid scoped approvals.

只缓存不可变输入及规则/环境版本下的昂贵解析结果；不缓存实时文件存在/hash验证。现有fixture证明机制而非流量增长。后续30/60/90天复盘仍等真实发布数据。
Cache expensive parsing only by immutable inputs and rule/environment version. Never cache current file existence/hash checks. Fixtures test mechanics, not traffic gains. Performance review still needs post-publication data.

## 2026-09-17 执行修订 / Execution Amendment

当前明确的 agent 升级指令即对此次本地修改的授权，不重复停在治理批准；网站发布、额外商业选择仍按各自范围办理。子步骤完成、纠正或状态回复不能结束未完成的总任务。超时只阻塞依赖该来源的分支；复用打开页、本地缓存和导出，继续其他工作，不将超时解释为任务取消。

An explicit agent-upgrade request authorizes its scoped local changes without another governance pause. Publication and unresolved business choices retain their own approval scopes. Finishing a substep, acknowledging a correction or answering status does not end an incomplete task. A timeout blocks only dependent work; reuse opened pages/cache/exports and continue independent tasks.

现有文章先做范围诊断；用户要求借鉴参考时，先完成并冻结参考画像审核，再做对比改写和终审。参考包变化必须使其消费者失效。Humanizer／Nuwa蒸馏规则要有最终正文引用及具体KEEP／REWRITE判断，诊断不等于已修改；同一writer合并。主词／辅助词以最终引用逐一核对，默认跨工艺、材料、成本、应用和采购方向比较，不把旧示例固定为候选。AnySearch仅在需搜索／提取且接口可用时执行；跳过应写实际原因。

Diagnose existing-article scope first. Reference-led revisions freeze reviewed profiles before comparison, editing and final audit; invalidate consumers when references change. Distilled Humanizer/Nuwa checks require grounded final-text decisions, with one writer merging edits; diagnostics alone do not prove editing. Check primary/supporting keywords against actual quotes. Compare process/material/cost/application/buying directions without anchoring on old examples. AnySearch runs when needed and available; record actual skip reasons.

## 用户复制粘贴交付与源头检查 / Copy-Paste Delivery and Source Diagnosis

### 固定默认与最后完成凭据 2026-10-28 / Locked default and completion evidence

Owner: Lostk。Review cadence: 交付合同、升级或入口路由变化后。本节是原交付能力的防回退约束；“输出正文”“继续”“重跑”“用新版Agent”继承完整文件范围，不能由Agent推断为纯文字/少图/少文件。仅实际用户明确指定本次其他格式才记录例外；`EXPLICIT_ALTERNATIVE.user_output_instruction`必须是 `{path,sha256}` 用户事件，含 `origin=HOST_USER_MESSAGE/source_ref/scope=DELIVERY_FORMAT_OVERRIDE/statement`。一句含糊的“输出正文”即使写进事件仍不能通过例外校验。

This preserves the original delivery capability across upgrades and continuations. Ambiguous requests retain the full package. An alternative requires the file-backed actual scoped user event described above; ambiguous wording remains insufficient even inside an event file.

“不只要纯文字”或“在完整文件包之外再附HTML”继续保留完整交付，不能作为格式替代。明确的“请输出整篇HTML代码”可按本次例外执行，但实际 ARTICLE_BODY 必须含整篇 HTML 结构；普通 TXT 不能冒充。Markdown 和纯文字例外也须对应实际主文件类型。

“Not just plain text” and HTML requested alongside a complete package retain the complete deliverable. An explicit whole-article HTML request is supported as a scoped exception, but its ARTICLE_BODY must contain actual article HTML; plain prose does not satisfy it. Markdown and text-only exceptions also bind the actual article file type.

完整手动Blog包最后创建 `reader_package`：`contract_version=reader-delivery-20261028-3`，以及 `archive/contract/receipt/visual_qa` 四份 `{path,sha256}` proof。archive 是实际ZIP；contract 是本节固定清单的 `manual_blog_review`；receipt 是实际 `validate_reader_package.py` 结果；`deliverables` 以 `ARTICLE_BODY/CHINESE_REVIEW/FAQ_SNIPPET/IMAGE_FIELDS/README` 为键绑定五个当前文件proof，hash必须与固定ZIP成员及对应runtime格式一致。visual_qa绑定五份Word当前hash、逐页PNG proof，以及FAQ的 `artifact_sha256/html_sha256/question_count`、`desktop_render/mouse_expand_all/keyboard_enter_collapse/mobile_render=PASS` 与截图proof。全部路径在本次run内。用：

For a complete manual package, bind the actual ZIP, fixed contract, validator receipt and current visual evidence in the handoff above. The deliverables map binds the five current files to their fixed ZIP members and runtime formats. Word evidence covers all five Word documents and every page; FAQ evidence binds the current snippet hash and question count to desktop/mobile and mouse/keyboard checks. Then run:

`python scripts/finalize_reader_delivery.py --run-dir <run> --handoff <run-relative-handoff.json> --receipt <completion-receipt.json>`

终检器必须实际复开ZIP，不接受裸 `PASS`，并返回供回复使用的下载链接。v9 `execution_integrity.delivery` 共享这一检查，三个公开final入口不另开豁免。新文章至少三张内容不同的独立图；已有文章可保留少于三张，但必须绑定当前已接受Plan的 `revision_scope`、本地原Word及完全一致的原图hash，不能只改scope标签。保留图基线须与scope的 baseline_path/baseline_sha256（Word基线）或 image_baseline:{path,sha256} 一致，合同 retained_image_baseline 另存 revision_scope_hash。独立终检器使用 `--plan <run-relative-accepted-plan.json>` 提供此上下文；不提供即按新文章数量下限检查。既有静态旧回执保留历史身份，不升级成新合同PASS。文件包PASS只表示格式与当前证据完整，不覆盖SEO门禁或WordPress发布。Rollback boundary：本次清单中的源码与镜像；逐文件hash检查后恢复基线，发现后续改动即停止覆盖。

The finalizer reopens the ZIP and emits its verified link; a status tag is insufficient. All three public v9 final routes share the check. New articles require at least three distinct standalone images. A smaller retained set needs the accepted Plan revision scope, its bound baseline Word and identical original image hashes; a scope label alone is insufficient. Bind the baseline and revision_scope_hash as described above, and pass --plan to the standalone finalizer for this exception. Historical receipts do not become new-contract PASS. File completion remains distinct from SEO approval and live publishing. Rollback only the listed source/mirror files after hash checks; preserve subsequent edits.

默认完整手动发布包采用 `PROSE_WITH_SEPARATE_FAQ`：可复制的英文图文 Word（正文、所需表格、真实内链、CTA、正文图片；FAQ位置明确标注），独立折叠 FAQ Word，实际图片包及单独图片字段文件，封面明确区分。只有明确要求整篇代码才给整篇 HTML 作为主交付。图缺失须列明，只有用户明确同意占位才可按该范围降级；可复制正文并不保证图片自动上传 WP。

Default complete manual packages use readable illustrated English Word, separate accordion FAQ Word document, actual image files and a standalone image-field guide. Preserve required tables, links, CTAs and body images, marking the FAQ insertion point and distinguishing the cover. Whole-article HTML is the primary deliverable only when requested. Missing images need a specific owner-approved placeholder exception. Copying prose does not guarantee WP media upload.

交付清单逐文件绑定 hash；Word 要实际检查 OOXML 的嵌入图片像素及位置、表格、链接和必要原句，不能只有 visual_qa/structural_qa 标签。图片字段文件按缩略图逐张给出文件名、唯一可发布的 `Alt text`、Title、Caption策略、Description、插入位置；`Alt text` 使用该文章位置的 `page_instance_alt`。内部元数据可保留 `media_default_alt`，但用户交付表不能同时列出「Media Library Alt」和「Article Alt」让发布者二选一。描述相似不是错误，不同画面套用泛泛同一段才应修正。Logo修正不得顺便删除已批准的技术标注。

Bind every delivered file by hash. Inspect actual OOXML image pixels/placements, tables, links and required quotes as well as rendered pages. The standalone field guide gives each thumbnail, filename, one publishable `Alt text` from `page_instance_alt`, Title, Caption policy, Description and placement. Internal metadata may retain `media_default_alt`, but the reader guide must not offer two competing Alt values. Similar descriptions are acceptable; generic duplication across distinct subjects needs revision. Logo edits must not silently remove approved technical callouts.

完整 Blog 默认统一为五份 Word：`01_Illustrated_Article_EN.docx`、`02_Chinese_Review_Draft.docx`、`03_FAQ_Accordion_EN.docx`、`04_Image_Fields_EN.docx`、`05_Publishing_Guide.docx`，加逐张图片并打包 ZIP。默认包不再含独立 TXT／HTML／Markdown／JSON。FAQ Word 给出中英文使用说明，精确原代码置于独立行 `===BEGIN FAQ HTML===` 与 `===END FAQ HTML===` 之间；只复制两标记之间的代码到 WordPress `Custom HTML`，保持引号、标签、缩进及换行。内部合同 `faq_html_sha256` 绑定提取代码；FAQ 渲染证据另绑定 `html_sha256`。五份 Word 都须逐页渲染检查，不能只改扩展名或把旧包链接当新版。旧包保留历史身份。

The default complete Blog ZIP contains the five named Word documents above plus the individual images; no loose TXT, HTML, Markdown or JSON. The FAQ Word includes bilingual use instructions and literal code between the standalone BEGIN/END marker lines. Copy only that code into WordPress `Custom HTML`, preserving quotes, tags, indentation and line breaks. Bind its exact UTF-8 source to `faq_html_sha256` and browser QA to `html_sha256`. Render and inspect all five Word documents. Renaming extensions or reusing an old ZIP link is not a format correction. Keep old packages historical.

### 每次交付的格式契约 / Per-run delivery-format contract

本门禁适用于每次用户可见的文件交付，不只适用于 Blog。单文件也要先确认用户要的格式、已有样式、文件内容与可打开性；多文件 ZIP 保存逐项名称／格式／用途／哈希的内部契约，复开后核对精确成员，默认排除工作文件与机器回执。`scripts/validate_reader_package.py` 的 `declared_reader_package` 模式校验一般 ZIP，`manual_blog_review` 模式再增加下述 Blog 专用固定清单与图文/FAQ 检查。

This gate covers every user-facing file delivery, not only Blogs. For a single file, confirm the requested format, established layout, content, and openability. For a multi-file ZIP, save an internal contract listing each member's name, format, purpose, and hash, reopen the archive, and exclude working files and machine receipts by default. `scripts/validate_reader_package.py` validates general ZIPs under `declared_reader_package` and applies the stricter checks below under `manual_blog_review`.

最终文件制作前，先在 run 内保存内部 `delivery-format-contract.json`，列明交付模式、用户的格式例外、每个必需文件的压缩包内名称／扩展名、实际图片数量、FAQ 分离规则、图片说明 Word 的逐张对应关系，以及 `企业知识（保密）` 的本次纳入决定。契约是机器校验依据，不进入给用户的压缩包。用户更改格式时创建新版契约并重验，不凭模型记忆沿用上一包。

Before creating final files, save an internal `delivery-format-contract.json` for the run. Declare the delivery mode, explicit user format overrides, each required archive name and extension, actual image count, FAQ separation, each image-to-Word-guide mapping, and the run-specific decision on `企业知识（保密）`. The contract is validation input, not a reader-package entry. A changed format requires a versioned contract and a fresh check; do not rely on memory of an earlier package.

默认 `PROSE_WITH_SEPARATE_FAQ` 的完整 Blog 审阅包固定为：`01_Illustrated_Article_EN.docx`（英文图文正文）、`02_Chinese_Review_Draft.docx`（中文审核稿）、`03_FAQ_Accordion_EN.docx`（独立折叠代码）、`04_Image_Fields_EN.docx`（每张实际图片后紧跟对应 WordPress 字段表）、`images/` 下逐张 PNG／WebP，以及可读 `05_Publishing_Guide.docx`；多文件统一装入 ZIP。图片说明 Word 必须嵌入与图片包一一对应的图片，逐张给出文件名、用途、位置、唯一 `Alt text`、Title、Caption 显示决定与文本、Description。不能降级成 TXT、只给字段文本，或把全部图片／全部描述分开放置。FAQ 不得混入正文 Word。独立 FAQ 代码必须包含作用域限定的卡片式 CSS、边框、间距、隐藏原生三角标记、关闭时「＋」／展开时「－」图标、键盘焦点样式及移动端布局；只有裸 `<details>`/`<summary>` 的代码不是已完成的折叠 FAQ。PlasticHubs 从 `templates/plastichubs-blog-faq-card.html` 生成并替换全部占位符，按审核通过的题数复制卡片；其他品牌使用各自获认可的样式。检查实际渲染，不仅检查标签存在。仅用户明示或交付目标必需时，才能改变上述格式或加入 HTML／JSON／Markdown 等技术文件。

The default complete `PROSE_WITH_SEPARATE_FAQ` Blog review package contains exactly the illustrated English Word article, Chinese review Word document, separate accordion FAQ Word document, image-field Word document, one PNG/WebP per approved image, and the publishing-guide Word document in a ZIP. In the image-field Word document, place each actual image immediately before its own WordPress field table: filename, purpose, placement, one `Alt text`, Title, caption visibility and text, and Description. A TXT inventory or fields divorced from their images is invalid. The FAQ code stays out of the article Word file. It must include scoped boxed-card CSS, spacing, hidden native disclosure markers, plus/minus state icons, keyboard focus styling and responsive layout. Bare `<details>`/`<summary>` tags do not meet the styled-accordion contract. For PlasticHubs, start from `templates/plastichubs-blog-faq-card.html`, replace every placeholder, repeat the item for the approved question count, and inspect its rendering. Other brands require their own approved styling, not automatic PlasticHubs branding. HTML, JSON, Markdown, or other technical formats require an explicit user request or documented target need.

常规全宽正文图的独立 PNG／WebP 默认至少 1200 px 宽；英文 Word 正文中，图像按原比例显示为可用文本栏宽的 90–98%，不能用小高度上限暗中缩窄。每次检查源文件与 Word 嵌入图的哈希、像素、顺序、宽度比例和纵横比。特殊构图须记录逐图例外；用户明确要求保留旧图排版时，只能记录本次已知不足，不能把例外当成未来标准。若执行 WordPress 实际上传或发布，还要看前台渲染宽度；仅本地 Word 检查不能宣称网站已验证。

For ordinary full-width body images, source PNG/WebP files should be at least 1200 px wide. In the English Word article, display each at 90–98% of the usable text column without distorting aspect ratio or silently shrinking it through a small height cap. Check source/embedded hashes, pixels, order, width ratios and aspect ratios on every delivery. Document image-specific design exceptions; an explicit request to preserve an old narrow layout records a known issue, not a new default. Live WordPress work additionally requires rendered-width inspection; local Word QA is not live-site verification.

所有 Word 成品先渲染逐页检查，再将每个交付文件的 SHA-256 写入内部契约。压缩后必须运行 `scripts/validate_reader_package.py`，复开 ZIP 并检查精确成员、扩展名、SHA-256、图片数、图片说明 Word 的嵌图数与逐图字段、FAQ 与正文分离；任何缺失、额外内部文件、格式替代或混排均失败。保留内部清单和回执供审计，不把它们当作用户成品。通过格式门禁不等于通过正式 SEO 发布审核或网站上线验证。

Render and inspect every Word page before hashing deliverables into the internal contract. After zipping, run `scripts/validate_reader_package.py` to reopen the ZIP and check exact membership, extensions, hashes, image count, embedded images and per-image fields in the Word guide, and FAQ separation. Missing items, extra internal files, substituted formats, or mixed FAQ content fail. Keep manifests and receipts internally. Passing this format gate is not a formal SEO release verdict or live publication proof.

WordPress 操作前确定真正渲染来源：Gutenberg、其 Classic block、独立 Classic Editor 或 Elementor 组件。页面存在 Elementor 正文时，修改 post_content 不等于修改前台组件。先定位实际组件和准确编辑链接，再一次性给出英文按钮名、文件、插入位置、预览及保存步骤。若预览无变化，核对是否写入、渲染源及版本，然后才检查缓存；不重复给同样的粘贴建议，不用猜测覆盖另一个内容源。发布授权与本地包装完成分开记录。

Before WP editing identify the actual rendering source: Gutenberg, its Classic block, standalone Classic Editor or Elementor widgets. Editing post_content does not update an independent Elementor body. Locate the correct component and exact editor link before supplying complete instructions with English button labels, files, placement, preview and save steps. Unchanged previews require checking insertion, renderer and revision before cache. Do not repeat ineffective paste instructions or overwrite a different source by guesswork. Publication approval is separate from local package completion.

## 参考辅助的现有文章修订 / Reference-Assisted Existing-Article Revision

保持主题、意图、主词及发布主体的局部修订采用原有 v9 router 的 `revision_scope`，不另建 router。字段：`kind=EXISTING_ARTICLE_REVISION`、`preserve_strategy=true`、当前 `target_url`、`primary_keyword`、用户指定 `reference_urls`、run 内 `baseline_path` 与 `baseline_sha256`、实际 `user_instruction`（`origin=HOST_USER_MESSAGE`、`source_ref`、`statement`）；state 绑定 `revision_scope_hash`。参考模式为 `USER_SUPPLIED`，不能伪填 Google Top-10 或声称验证了当前搜索排序。更换主词、主题或意图仍回到候选选题审核。

Scoped edits preserving topic, intent, primary keyword and publisher use `revision_scope` in the existing v9 router. Bind the actual user request, current target, supplied reference URLs and immutable baseline with the fields above. The state binds its scope hash. USER_SUPPLIED references are not verified Google Top-10 results; strategy changes still return to candidate review.

所有指定参考必须先解析、独立审核、实际入库／检索并冻结，再进行对比修订。每条 source 的 `review_completion={path,sha256}` 指向真实宿主完成记录：`origin=HOST_TASK_RESULT`、`status=COMPLETED`、不同的 `task_id`／`writer_task_id`、`input_scope=SNAPSHOT_ONLY`、当前 `snapshot_hash`／`review_hash` 和带 hash 的 `raw_result`。缺少证明不是参考已通过。期望图沿用既有数据结构，但在此模式只代表用户参考集合，不能称为当前 SERP 全貌。

Parse, independently review, persist/retrieve and freeze every supplied reference before reference-led revision. Each source completion proof binds its current snapshot/review to a completed isolated host result and hashed raw result. The expectation-map structure is reused for the supplied set; it does not establish current SERP coverage.

最终终审的宿主完成记录还绑定 `review_hash`、`plan_bundle_hash`、`marketing_policy_binding`。外部规则处置为 `KEEP_JUSTIFIED` 或 `REWRITE_APPLIED`；后者提供带 hash 的 `before_draft`、实际 `before_quote` 和最终引用，不把诊断等同于改写。修订审核绑定基线能力清单及独立完整性审核，逐条保留／调整；弱化或删除适用卖点才需精确范围的负责人批准。最终回执明确 `content_scope=EXISTING_ARTICLE_REVISION`，与整套新文章流程验收区分。

Final host review additionally binds the current review, Plan bundle and marketing policy. Rewrites require a hashed before draft and actual before/final quotes. Baseline capability inventory and independent completeness review prevent unrecorded reductions; exact owner approval is required for applicable selling-point removal or weakening. The release receipt names EXISTING_ARTICLE_REVISION rather than full new-article pipeline coverage.

基线策略另绑定 `baseline_strategy={baseline_sha256,primary_keyword,intent,article_type,selected_primary_intent,selected_content_format}` 及 `baseline_strategy_review={path,sha256}`：真实独立宿主诊断为 `BASELINE_ARTICLE_ONLY`，绑定 `strategy_hash`、基线文件和 raw_result。Bundle／检索／Plan 标签与此基线逐一一致；实际改变策略仍回原上游审核。独立参考投喂同样验证 `review_completion`，缺失则接入 Reference Profile Audit，不以旧 context 字符串代替实际返回。

Baseline strategy and a completed isolated host diagnosis bind the original keyword, retrieval intent/type and Plan intent/format labels to the actual article. Bundle, retrieval and Plan values must match; strategy changes return upstream. Standalone reference ingestion uses the same actual completion validator and inserts Reference Profile Audit when evidence is missing.


### Beginner visual coverage and review preview / 零基础图解覆盖与审核预览

每个 H2 都要审核 REQUIRED/OPTIONAL/NOT_NEEDED，记录读者问题、当前正文引用、理由和对应实际图片。隐藏机构、剖面或过程顺序难以仅用文字理解时标 REQUIRED，并在相关段落放置解释性图；三张只是下限，不能用三张产品照代替所需的机理图，也不为数量插装饰图。Info 和独立 Audit 先判断理解缺口，再由 Image 补图。

Assess every H2 as REQUIRED/OPTIONAL/NOT_NEEDED, recording its reader question, exact current quote, reason and actual image mapping. Mark hidden mechanisms, cutaways or sequences REQUIRED when prose alone is unclear; place an explanatory visual next to the relevant passage. Three is a floor, not a target or cap. Product photos do not waive needed mechanism diagrams; avoid decorative filler. Info and independent Audit identify comprehension gaps before Image resolves them.

reader-delivery-20261028-3 强制绑定 article_source 与 visual_coverage:{path,sha256}。coverage 含 status=PASS、article_sha256 及 sections:[{heading,need,reader_question,quote,reason,images:[实际文件名]}]；覆盖当前全部 H2，REQUIRED 不能为空图或指向包外文件。语义准确性仍需实际独立审核，状态标签不证明图解讲对了。

The v2 handoff binds article_source and the hashed visual_coverage file above. Cover every current H2 and resolve each REQUIRED row to packaged image filenames. Semantic correctness still needs the actual independent review; status tags cannot certify what an image teaches.

最终回复必须交可打开的当前审核预览。reader_package.review_preview 含 status=READY_FOR_USER_REVIEW（或实际已审核状态）、url、article_sha256、archive_sha256、file 与 screenshot 两个 proof；缺少预览或引用旧包时不能宣称文件交付完成。预览可用不等于用户已看过或批准上线；线上发布仍按真实用户批准执行。旧 v1 凭据保留历史身份，不自动升级。

Return an openable current review preview. The review_preview record binds its URL, article/package hashes, file and screenshot proofs. A missing preview or one tied to an old package blocks completion. Preview readiness is distinct from user review and publishing approval. Retain old v1 receipts as historical records.
