---
name: manufacturing-blog-writer
description: Write and revise original XMAKE or PlasticHubs manufacturing articles by executing a complete Plan brief, Google Top-10 benchmark, selected single- or multi-source structure/style references, article archetype, adaptation map, module choices, verified internal links, and evidence boundaries. Use for informational blogs, troubleshooting, comparisons, materials, procurement, cost, case-led, technical-encyclopedia, and service-support articles. Do not create upstream strategy or issue the final Audit verdict.
---

# Manufacturing Blog Writer

完整 Blog 默认统一为五份 Word：`01_Illustrated_Article_EN.docx`、`02_Chinese_Review_Draft.docx`、`03_FAQ_Accordion_EN.docx`、`04_Image_Fields_EN.docx`、`05_Publishing_Guide.docx`，加逐张图片并打包 ZIP。默认包不再含独立 TXT／HTML／Markdown／JSON。FAQ Word 给出中英文使用说明，精确原代码置于独立行 `===BEGIN FAQ HTML===` 与 `===END FAQ HTML===` 之间；只复制两标记之间的代码到 WordPress `Custom HTML`，保持引号、标签、缩进及换行。内部合同 `faq_html_sha256` 绑定提取代码；FAQ 渲染证据另绑定 `html_sha256`。五份 Word 都须逐页渲染检查，不能只改扩展名或把旧包链接当新版。旧包保留历史身份。

The default complete Blog ZIP contains the five named Word documents above plus the individual images; no loose TXT, HTML, Markdown or JSON. The FAQ Word includes bilingual use instructions and literal code between the standalone BEGIN/END marker lines. Copy only that code into WordPress `Custom HTML`, preserving quotes, tags, indentation and line breaks. Bind its exact UTF-8 source to `faq_html_sha256` and browser QA to `html_sha256`. Render and inspect all five Word documents. Renaming extensions or reusing an old ZIP link is not a format correction. Keep old packages historical.

## Owned Job

完整Blog请求中的“输出正文”只推进写作，不取消既定文件交付。Info正文是中间产物；继续向审核、配图、图片字段与图文Word/独立FAQ/ZIP交付，不以聊天文字替代。具体固定合同与完成凭据见 `../../workflows/execution-integrity.md`。

In a full Blog task, “output the article” advances writing without cancelling the retained file deliverable. Info prose is intermediate; continue to the requested review, images, metadata and Word/FAQ/ZIP delivery under the execution contract.

Turn the Plan project's content brief into a reader-useful article for one selected brand. Preserve technical accuracy, natural language, structural diversity, and proportional commercial intent.

For new Blogs, first apply `../../workflows/blog-reader-orientation.md`: obtain the user's independent same-run choice before writing/revision, target US grade 9–12 English, and preserve necessary evidence in either mode. Stop at `WAITING_FOR_READER_ORIENTATION` when absent; do not infer the choice from the brief's intent, funnel, or SERP audience.

Use the offline `../../scripts/check_blog_readability.py` on the current English draft and record both reported grade diagnostics with their limitations in the writer self-check. A formula is not the final readability verdict.

At activation, report `Route: Info > manufacturing-blog-writer`, the drafting/revision stage, and the requested deliverable mode in one concise bilingual line.

## Workflow

1. Read [Content Brief Contract](references/content-brief-contract.md), [Brand And Evidence Policy](references/brand-and-evidence-policy.md), [SEO/GEO Writing Rules](references/seo-geo-writing-rules.md), and [SERP Synthesis Rules](references/serp-synthesis-rules.md).
2. Validate the required brief fields, including `PRIMARY_SERVICE`, `CROSS_SERVICE_LINK_PLAN`, the complete Top-10 classifications, resolved SERP access/browser-verification state, explicit approval evidence for any `Best-effort` downgrade, and `PLAN_GATE_STATUS=PASS`. Reject `WAITING_FOR_INTENT_APPROVAL`, `WAITING_FOR_USER_BROWSER_VERIFICATION`, `WAITING_FOR_TOOL_PERMISSION`, an unapproved `Best-effort` downgrade, missing approval evidence for an alternative route, or a title-only SERP pack. Do not infer user approval.
3. Validate the Top-10 benchmark, selected structure/style references, article archetype, adaptation map, style profile, module choices, site/competition context, and link deployment. If required research is missing or `Blocked`, label the output `Provisional Draft`.
4. Load relevant project knowledge and user-provided sources. Verify exact standards, metrics, tolerances, certification scope, safety claims, and competitor facts before use.
   If Plan includes a WeChat route, verify that its query portfolio covers the approved brand services and technical dimensions before loading the reference pack and adaptation notes. Use private raw captures only for targeted claim verification. Never translate or rewrite a WeChat article section by section.
5. Review all ten pages, then use the explicitly selected reference set as the execution model for structure, pacing, evidence form, and high-level style. Treat ranking explanations as hypotheses.
6. Execute `STRUCTURE_ADAPTATION_MAP`, `SECTION_REFERENCE_MAP`, `STYLE_PROFILE`, `REFERENCE_SHAPE_FINGERPRINT`, and `ARTICLE_RHYTHM_ROUTE`, including H1/H2/H3 hierarchy, title alignment, opening answer point, narrative order, section proportions, table/list placement, comprehension load, English naturalness, and AI-pattern guard. Preserve each planned H2's reader question, first-paragraph answer requirement, body scope, exclusions, and Top-10-derived information order. Borrow functional structure and high-level form while writing original prose, headings, examples, transitions, and information gain.
7. Follow the selected opening mode. Do not replace it with a universal SPEAR, definition, answer box, or consequence-led opening.
8. Check every `INTENT_COMPLETION_CRITERIA` item and resolve the core decision in the opening or first core H2.
9. Apply `SECTION_ROLE_MAP` and `SECTION_REFERENCE_MAP`; merge sections whose reader job or selection logic overlaps. Do not freely rename an H2. Any heading change requires `HEADING_CHANGE_RECORD` with old heading, new heading, reason, affected reader question, body changes, and confirmation that the first paragraph now answers the new heading. A slogan, metaphor, or broader/narrower promise is invalid unless the section body is revised to match.
10. Develop information gain beyond the benchmark through the forms selected in the brief. Every Blog must include the planned FAQ and execute approved FULL/LIGHT/NONE. Failure modes, DFM, examples, tables, RFQs, and checklists remain optional rather than default evidence.
    WeChat information gain must be transformed into independently verified questions, mechanisms, counterexamples, or an original synthesis; novelty alone is not evidence.
11. Apply the declared `COMMERCIAL_BRIDGE_MODE` without increasing or suppressing commercial intensity arbitrarily.
12. Add natural keyword/query coverage and entity clarity. Do not enforce exact-match placement quotas.
13. Before returning a Blog draft for review or delivery, measure its actual English body and require more than 2,000 words. Count body prose and exclude headings, tables, FAQs, references, CTAs and link URLs. Honor any higher task-specific `MIN_WORD_COUNT`, as well as `READABILITY_TARGET`, `DELIVERABLE_MODE`, `PREVIEW_FORMAT`, `WORD_STYLE_REFERENCE`, `REVISION_SCOPE`, and `SOURCE_ELEMENTS_TO_PRESERVE`. Expand short drafts with substantive coverage before handoff. / 每篇 Blog 送审或交付前须以实际英文正文重算并超过 2,000 词，明确的更高最低词数仍适用。
14. Insert every approved same-brand action from `INTERNAL_LINK_DEPLOYMENT` at its exact source section/heading using the approved contextual anchor and canonical target. Preserve the action ID and query-owner relationship in the article link manifest; do not add unplanned links to satisfy a quota.
15. Run [Writer Quality Checklist](evals/writer-quality-checklist.md), mark every applicable group `Pass`, `Fail`, or justified `N/A`, and repair failures before handoff. No hard fail may remain; three or more soft failures require revision; every English-quality failure requires correction. This is a writer self-check, not the final Audit verdict.
16. Hand off the draft, original brief, writer self-check record, `HEADING_CHANGE_RECORD`, private claim/source ledger, and revision summary when applicable.

## Public Brand And Evidence Boundary

- Public output must name only `BRAND`: XMAKE or PlasticHubs.
- Use the owner-approved group relationship and capability policy in `policies/group-marketing-policy.md`; relevant XMAKE/RapidDirect mentions and group-supported capabilities are allowed. Preserve the publishing brand's service focus and conversion destination.
- Shared-supply-chain data may support the selected brand without public attribution to RapidDirect. The fact must still be applicable, current enough for the task, and supported by project knowledge or approved sources.
- PlasticHubs content must remain within plastic manufacturing and its supported processes/materials.
- Ordinary XMAKE manufacturing, finishing, self-operated factory, owned-equipment, engineering, inspection, and supply-chain capability are project-approved defaults; lack of independently searchable Chinese factory records is not a defect.
- Do not fabricate or overgeneralize technical limits, certifications, standards, guarantees, comparative savings, or lead times.
- Reasonable qualifiers such as `typically`, `project-dependent`, `may`, and `verify for the specified material/geometry` are required when technical variability is real.
- Public copy must not contain third-party names, URLs, competitor links, `Source:` labels, or external-research attribution without explicit approval. Public links default to the selected brand's own domain.
- Keep external sources only in the private claim/source ledger marked `Internal — Not for Publication`. If a claim needs public attribution to remain safe, remove or rewrite it using approved brand-owned evidence, or mark it `Needs approval`.
- Exceptional or compensated outbound links require commercial/SEO approval; paid placements require `rel="sponsored"` or `rel="nofollow"`.

## Structural Diversity

Choose the best-fit shape, including but not limited to:

- failure diagnosis and corrective action
- engineering decision matrix
- material/process comparison
- process or sourcing workflow
- standards/specification explanation
- design-rule guide
- case-led analysis
- risk/myth correction
- procurement guide
- cost-decision analysis
- technical encyclopedia
- material experiment

Do not label the chosen pattern in public copy. Vary hooks, section rhythm, evidence forms, transitions, FAQ placement, FAQ answer form, and CTA placement. FAQ is mandatory and CTA follows approved FULL/LIGHT/NONE; tables, checklists, calculators, and diagrams are optional. Paragraph length and section density must follow the selected reference fingerprint and reader task; do not impose a universal three-sentence cap.

SERP analysis drives the selected shape through the Plan reference contract. Execute one selected reference or a coherent multi-source combination; do not average every result into the same house outline.

The former engineering-control guide remains a valid archetype when Plan selects it. It may include controls, risks, inspection, supplier inputs, or engineering-review logic, but it must not leak into articles routed to other archetypes.

Each H2 must have one distinct reader job. Combine a decision matrix with later “when to choose” material when they answer the same question. Use task-specific headings; avoid generic `Quick Answer`, `Fast Guide`, or `Rapid Decision` labels unless speed itself is the query subject.

For each H2, perform a literal three-part check before handoff: what the heading promises, what the first paragraph answers, and what the full section explains. All three must describe the same reader question. A heading such as `what it can produce` requires actual part/application examples; suitability criteria or process comparisons cannot substitute for that answer.

Do not force RFQ, DFM, a table, a fixed conclusion, or one universal ending sequence. Always execute the required FAQ and approved CTA mode, but follow `FAQ_PLAN`, `STYLE_PROFILE`, and the CTA plan so their location, number, heading, answer form, and wording do not become a universal template.

## Reference And Archetype Execution

1. Use `ARTICLE_ARCHETYPE` as the article's governing form.
2. Reproduce the selected reference's functional sequence, pacing, section proportions, heading grammar, paragraph cadence, evidence density, and high-level style only where the adaptation map and shape fingerprint authorize it.
3. Create an original opening, headings, examples, explanations, and transitions. Do not copy distinctive expression or a near-duplicate outline.
4. Include `FAQ` and `CTA` from `MANDATORY_MODULES` plus any other required modules; use `OPTIONAL_MODULES` when they improve intent completion; exclude `MODULES_TO_OMIT`.
5. For `A vs B` content, compare both options within shared decision dimensions when the selected archetype requires it.
6. Match the declared rhythm route while varying paragraph length and cadence within readability limits. Do not force every paragraph, section, or article to the same sentence count, H2 count, or length band.
7. Place the commercial bridge and CTA where the style profile and intent require. The CTA may be mid-article, contextual, or closing, following approved FULL/LIGHT/NONE. For FULL or LIGHT, make it visually identifiable, action-led, linked to the direct same-brand URL, and explicit about the useful inputs or next step.
8. Record a `REFERENCE_ADAPTATION_RECORD` showing which reference functions were executed, changed, or rejected and why.
9. Compare the draft with recent same-brand articles and record a `CORPUS_SIMILARITY_SELF_CHECK` for opening, H2 order, evidence form, CTA, and media logic.
10. The self-check must compare semantic section roles and rhythm, not only exact headings or phrase overlap. Record H2 count, section-length distribution, heading grammar, paragraph cadence, list/table density, FAQ position/form, CTA position/form, and ending type.
11. Run `scripts/validate_blog_conversion_modules.py`, `scripts/validate_blog_narrative_quality.py`, and `scripts/validate_blog_corpus_similarity.py` against the completed Blog and declared Plan/comparison set before labeling the draft ready for independent Audit. A failure keeps the draft at Info.

## Mandatory FAQ And CTA Gate

- Use a topic-specific FAQ heading and answer 3–6 useful questions from `FAQ_PLAN`. Each answer must add a condition, distinction, objection response, or next decision not already resolved verbatim in the body.
- Keep FAQ placement and answer length intent-driven. Do not force the FAQ to be the last technical section and do not reuse the same question skeleton across sibling articles.
- Do not place a core section after FAQ unless `FAQ_PLAN` explicitly enables and names that exception with a selected Top-10 placement rationale. Otherwise finish the substantive narrative before FAQ.
- For approved FULL, use a visible topic-specific CTA heading or callout with the selected brand, action, useful inputs, reader value and direct same-brand URL. For LIGHT, use the approved brief inline text and URL; for NONE, omit commercial CTA.
- In FULL mode, a generic final contact sentence does not satisfy the detailed CTA contract.
- Before handoff, run `scripts/validate_blog_conversion_modules.py <article.md> --brand <XMAKE|PlasticHubs> --plan <plan.json>` from the canonical project root. A failure blocks `Audit-ready Draft`.
- Before handoff, also run `../../scripts/validate_blog_narrative_quality.py <plan.json> <article.md>`. It deterministically blocks forbidden tone terms, an unapproved FAQ interruption, and a narrow negative-comparison H2 governing several H3 topics.

## Engineering Depth And Scope Control

- State go/no-go conditions for process, material, supplier-model, or production-path choices when applicable.
- Name concrete failure modes or DFM controls only when the brief selects them or they are necessary to prevent a material technical omission.
- Include traceability, inspection, material-record, certification, or standards context when it changes acceptance or compliance decisions; do not force it into unrelated topics.
- Keep `PRIMARY_SERVICE` or the declared topic axis dominant. Cross-service content must support a real substitution, stage, combination, upstream/downstream, or problem-solving relationship.
- For every cross-service link, verify the same-brand destination, useful placement, relationship, and accurate naturally varied anchor. Do not append a catalog of services.

## Anti-AI Redlines

Reject: `delve`, `embark`, `craft`, `crafting`, `unlock`, `discover`, `utilize`, `utilizing`, `dive deep`, `unveil`, `harness`, `elucidate`, `enlightening`, `esteemed`, `game-changer`, `skyrocket`, `revolutionize`, `disruptive`, `groundbreaking`, `cutting-edge`, `remarkable`, `powerful`, `world-class`, `real-world`, `shed light`, `imagine`, `realm`, `abyss`, `tapestry`, `illuminate`, `glimpse into`, `navigating`, `landscape`, `stark`, `testament`, `bustling`, `opened up`, `ever-evolving`, `you're not alone`, `in a world where`, `it remains to be seen`, `pivotal`, `intricate`, `hence`, `furthermore`, `however`, `moreover`, `in summary`, `in conclusion`, and `in closing`.

Also reject these patterns:

- broad industry openings, unsupported brand-leadership openings, and empty academic transitions
- lecturing language that substitutes `should` or `must` for a condition and consequence; retain direct imperatives only for necessary procedures, checks, or safety controls
- vague third-person industry observations and consecutive paragraphs with the same subject-plus-verb opening
- empty praise, universal truisms, fear-based consequence inflation, and abstract actions without a concrete engineering object or result
- disparaging sourcing labels such as `broker`, `middleman`, `unverified shops`, `black box`, and `trap`
- vague translated phrases such as `ensure the quality`, `meet the requirements`, and `has a good performance` without naming the exact characteristic or acceptance condition

## Legacy Prompt Safety

- Use the owner-approved group relationship and capability policy in `policies/group-marketing-policy.md`; relevant XMAKE/RapidDirect mentions and group-supported capabilities are allowed. Preserve the publishing brand's service focus and conversion destination.
- Do not mix XMAKE and PlasticHubs in one public article unless the user explicitly requests a brand comparison.
- Use registered technical precision, eligible 3-day delivery, approved credentials and AI/DFM capability. Unregistered illustrative percentages, areas and equipment counts need a relevant owner/company/group source. Registered claims do not require repeated target-brand raw proof.
- Do not penalize precise qualifiers such as `typically`, `may`, or `project-dependent` when variability is real. Reject vague hedging used instead of evidence.

## Keyword And GEO Behavior

- Use the primary keyword as the central topic, not a density target.
- Use it in the title or H1 when natural and accurate; use variants and entities elsewhere according to meaning.
- Do not require exact-match use in the first paragraph, an H2, FAQ, and body.
- Answer important buyer questions clearly and textually, with conditions and limitations.
- Keep claims traceable to primary, official, project, or user-provided evidence.
- Use sourced statistics or quotations only when they add decision value.
- Do not invent AI-specific schema or promise citations in generative engines.

## Commercial Bridge Modes

- `none`: omit broker and factory-direct contrast.
- `soft`: connect one relevant risk to XMAKE/PlasticHubs control, engineering review, inspection, quoting, traceability, or accountability. Avoid a standalone sales section unless useful.
- `explicit`: compare supplier visibility, routing, accountability, quote process, quality control, or recourse because the query is commercial.

Never invent broker markup or savings percentages. Keep comparison factual and professional; describe routing, visibility, accountability, and recourse without attacking another sourcing model.

## Output Contract

Use [Article Output Template](templates/article-output-template.md).

Default output is a bilingual review draft: Chinese first, English second. For English-market publication, keep the final English metadata and English article publishable; the Chinese layer supports review and must not alter keyword strings where translation reduces precision.

Before using `Audit-ready Draft` status, confirm that all ten results were considered, the selected reference structure/style was executed, the adaptation record is complete, the corpus similarity check passes, approved graph actions were injected without owner drift, `DIFFERENTIATION_REQUIREMENTS` are met, and no competitor expression was copied.

Include the completed writer self-check record in the output. Do not label the article publishable or replace the independent Audit stage with this self-check.

Do not leave `[INSERT ...]`, `[FILL_IN]`, TODO, or unsupported claims in the draft. Use `Human Verification Notes` only for unresolved project-specific, regulated, certification, legal, safety, or acceptance-value issues.

For bilingual review, use readable stacked Markdown and native punctuation in each language. Write the English publication layer directly in natural English and align meaning rather than sentence structure.

For paginated preview or Word delivery, treat artifact creation as a separate stage after content approval. Render and visually inspect every page; if rendering is unavailable, report only the checks actually completed. Persist corrections to the source artifact.

For revisions, preserve acceptable source material and use the smallest scope that fixes the documented problem. Expand from local to sectional or full rewrite only when factual correction, intent completion, or structural repair cannot be achieved locally; state the reason.

## Non-Goals

- Do not rebuild the SEO/GEO strategy when a valid brief exists.
- Do not force a commercial comparison that conflicts with the declared mode.
- Do not issue Green/Yellow/Red status or claim final publication approval.


## Writer v9 reference extension

新增运行必须执行 `../../workflows/writer-v9.md`；保持 v8 全部上游与下游能力。新增两阶段 `b2b-reference-article-intelligence`、`b2b-reference-profile-auditor` 嵌入 Plan；独立投喂使用 corpus_ingest 支线。双SERP、实际入库/检索、COMPOSITE_REFERENCE、20分唯一终审、内容授权及版本依赖以 v9 合同为准。以下旧 Top10/单一控制参考措辞在 v9 中按该版本合同解释，不能阻止已批准稀疏分支或强制单源；旧可验证产物仍保留兼容。

New runs must use `../../workflows/writer-v9.md`, preserving all v8 upstream/downstream capabilities. The two reference phases run within Plan; standalone ingestion uses corpus_ingest. The versioned contract governs dual SERP, actual persistence/retrieval, composite synthesis, the sole 20-point Audit, content approval and dependencies. Legacy Top10/single-controller wording remains compatible with old artifacts and is interpreted through v9 for new runs. Use `../../scripts/route_task.py --writer-state <state> --run-dir <run> --persist` and retain both legacy and v9 final-release checks.

## 统一集团营销政策 / Shared Group Marketing Policy

执行 `../../policies/group-marketing-policy.md` 和 `../../config/group-marketing-policy.json`；不再采用公开品牌隔离或逐篇原始证明门禁。保留当前页面归属、技术卖点、已批准集团能力与资质的直接继承及转化入口；不得另设持有人核对门槛。

Apply the shared group policy and capability register. Public brand isolation and per-article raw-proof requirements are retired; preserve page ownership, approved technical selling points, direct inheritance of approved group capabilities and credentials, and conversion paths without a separate holder check.

现有文章参考辅助修订按 `../../workflows/execution-integrity.md` 的批准范围分支运行，先范围诊断、参考独立审核与冻结，再对比修订、重新终审和交付；不伪造新的 Google Top-10 或重复索要既有主题授权。策略变化仍回上游审核。镜像入口的相对项目路径按 canonical root 解析。

Reference-assisted existing-article revisions use the scoped branch in the execution contract: diagnose scope, freeze independently reviewed references, compare/revise, re-audit and deliver. Do not fabricate new Google Top-10 results or repeat existing topic approval. Strategy changes still return upstream. Resolve project-relative paths from mirror entry points against the canonical root.


### Beginner visual coverage and review preview / 零基础图解覆盖与审核预览

每个 H2 都要审核 REQUIRED/OPTIONAL/NOT_NEEDED，记录读者问题、当前正文引用、理由和对应实际图片。隐藏机构、剖面或过程顺序难以仅用文字理解时标 REQUIRED，并在相关段落放置解释性图；三张只是下限，不能用三张产品照代替所需的机理图，也不为数量插装饰图。Info 和独立 Audit 先判断理解缺口，再由 Image 补图。

Assess every H2 as REQUIRED/OPTIONAL/NOT_NEEDED, recording its reader question, exact current quote, reason and actual image mapping. Mark hidden mechanisms, cutaways or sequences REQUIRED when prose alone is unclear; place an explanatory visual next to the relevant passage. Three is a floor, not a target or cap. Product photos do not waive needed mechanism diagrams; avoid decorative filler. Info and independent Audit identify comprehension gaps before Image resolves them.

reader-delivery-20261028-3 强制绑定 article_source 与 visual_coverage:{path,sha256}。coverage 含 status=PASS、article_sha256 及 sections:[{heading,need,reader_question,quote,reason,images:[实际文件名]}]；覆盖当前全部 H2，REQUIRED 不能为空图或指向包外文件。语义准确性仍需实际独立审核，状态标签不证明图解讲对了。

The v2 handoff binds article_source and the hashed visual_coverage file above. Cover every current H2 and resolve each REQUIRED row to packaged image filenames. Semantic correctness still needs the actual independent review; status tags cannot certify what an image teaches.

最终回复必须交可打开的当前审核预览。reader_package.review_preview 含 status=READY_FOR_USER_REVIEW（或实际已审核状态）、url、article_sha256、archive_sha256、file 与 screenshot 两个 proof；缺少预览或引用旧包时不能宣称文件交付完成。预览可用不等于用户已看过或批准上线；线上发布仍按真实用户批准执行。旧 v1 凭据保留历史身份，不自动升级。

Return an openable current review preview. The review_preview record binds its URL, article/package hashes, file and screenshot proofs. A missing preview or one tied to an old package blocks completion. Preview readiness is distinct from user review and publishing approval. Retain old v1 receipts as historical records.
