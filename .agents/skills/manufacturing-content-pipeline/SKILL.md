---
name: manufacturing-content-pipeline
description: Route and execute XMAKE or PlasticHubs manufacturing blog work through Top-10 Plan with query ownership and an internal-link graph, Info, independent Audit, B2B Image, WordPress Image Metadata, Final Output with rendered-link validation, and optional post-publication Performance Review. Use for complete article production, an approved Plan brief, an existing article, audit-only work, upstream rollback, article revision, 30/60/90-day review, or legacy entry points.
metadata:
  owner: Lostk
  lifecycle_stage: governed
  maturity_tier: governed
  review_cadence: monthly
---

# Manufacturing Content Pipeline

## Owned Job

### Retain the delivery scope

默认完整 Blog 交付固定为 `PROSE_WITH_SEPARATE_FAQ`。续跑、“输出正文”和升级不缩减这个范围，也不结束在 Info 聊天文字。按 `../../workflows/execution-integrity.md` 保留既定文件清单；完整文件交付的最后一步必须执行 `../../scripts/finalize_reader_delivery.py` 并返回其已核验 ZIP 链接。只有用户明确指定的格式例外才改变本次范围，记录真实事件，不把含糊请求作为例外。

Retain the full Blog file scope across continuation, “output the article,” and upgrades. Follow the fixed inventory in the execution contract and run the file-backed finalizer before reporting file-delivery completion. Only an explicit scoped user format instruction changes this default; ambiguous requests do not.

真实任务开始前检查 `../../config/next-real-seo-feedback.json`；若为 PENDING，结束（含暂停或阻塞）时必须按 `../../templates/live-platform-feedback.md` 主动向用户反馈实际平台读取结果。模拟测试和文档任务不消耗此要求。

Before a real task, check `../../config/next-real-seo-feedback.json`. If PENDING, proactively deliver actual platform-access feedback at completion, pause or blockage using the referenced template. Synthetic tests and documentation do not consume this requirement.

Act as the sole top-level router. Coordinate specialist skills without merging their prompts, scratch context, or authority.

完整 Blog 默认统一为五份 Word：`01_Illustrated_Article_EN.docx`、`02_Chinese_Review_Draft.docx`、`03_FAQ_Accordion_EN.docx`、`04_Image_Fields_EN.docx`、`05_Publishing_Guide.docx`，加逐张图片并打包 ZIP。默认包不再含独立 TXT／HTML／Markdown／JSON。FAQ Word 给出中英文使用说明，精确原代码置于独立行 `===BEGIN FAQ HTML===` 与 `===END FAQ HTML===` 之间；只复制两标记之间的代码到 WordPress `Custom HTML`，保持引号、标签、缩进及换行。内部合同 `faq_html_sha256` 绑定提取代码；FAQ 渲染证据另绑定 `html_sha256`。五份 Word 都须逐页渲染检查，不能只改扩展名或把旧包链接当新版。旧包保留历史身份。

The default complete Blog ZIP contains the five named Word documents above plus the individual images; no loose TXT, HTML, Markdown or JSON. The FAQ Word includes bilingual use instructions and literal code between the standalone BEGIN/END marker lines. Copy only that code into WordPress `Custom HTML`, preserving quotes, tags, indentation and line breaks. Bind its exact UTF-8 source to `faq_html_sha256` and browser QA to `html_sha256`. Render and inspect all five Word documents. Renaming extensions or reusing an old ZIP link is not a format correction. Keep old packages historical.

## Execution

1. Read `references/migration-boundary.md`, `../../workflows/route-policy.md`, `../../workflows/article-pipeline.yaml`, `../../workflows/handoff-contract.md`, and `../../policies/context-isolation.md`.
2. Classify the request as `full_pipeline`, `phase_only`, `standalone_image`, or `performance_review`, then detect the latest verifiable input artifact.
3. Create a run ID and task envelope using `../../schemas/task-envelope.schema.json`.
4. Insert at the latest safe stage: a supplied article starts at Audit; a supplied approved brief starts at Info; an unresolved topic/keyword starts at Topic Opportunity; explicitly adopted inputs resolve CTA then enter Plan; an audited article starts at B2B Image, WordPress Image Metadata, or Final Output according to the verifiable asset/manifest state; a published URL with dated performance data starts at Performance Review.
5. Roll back only when a downstream gate identifies an upstream defect. Audit may return a local or sectional issue to Info, or a strategy/intent/architecture defect to Plan; re-run every affected downstream stage before continuing.
6. Pass only the fields declared in the handoff contract. Keep raw conversation, private research, and scratch notes out of downstream context.
7. Validate the requested output and record one truthful terminal state for the complete requested scope. `PHASE_READY` means dispatch the next authorized stage; a completed substep or status reply does not end unfinished work. Pause only for genuinely missing user input/approval or unavailable dependent resources, continuing independent work.
   On resume, read the last checkpoint and verify the referenced state file and hash, then enter the latest valid stage. Inherit still-valid user decisions; never restart Plan or request a repeated approval solely because a tool call, turn, or token window ended. Keep large snapshots, word-level metrics, images, and logs as hashed sidecars rather than copying them into every handoff or checkpoint. Run one independent reviewer per frozen artifact; retry only failed tooling or the affected review after a content change.
   For v9 Plan-to-Writer model context, run `python scripts/build_compact_writer_handoff.py <plan-bundle.json> <handoff.json>` and pass this bounded view plus the approved brief/section map. The full bundle remains on disk for the existing mechanical gates and targeted evidence lookup; the compact view never itself counts as a gate PASS. Do not paste the complete five-profile metrics or raw page bodies into each model turn.
8. When task-relevant, load registered private sources through `../../config/private-resource-sources.yaml` and enforce `../../policies/private-resource-policy.md`. Local use is allowed; package/export requests require a fresh enterprise-knowledge inclusion decision.
9. When the user explicitly requests WeChat Official Account references, run `wechat-manufacturing-research` before Plan research or before an Info revision. First generate a brand-wide or topic-focused query portfolio from service scope, Semrush evidence, live Google language, and the manufacturing ontology; do not require the user to know engineering terms. Store its output as a private auxiliary pack; it does not satisfy or replace the Google Top-10 gate.
10. Require Plan to emit a machine-readable brief and run `../../scripts/validate_plan_gate.py --receipt <run>/plan/plan-gate-receipt.json`. Proceed to Info only when it returns `PASS`. Preserve `WAITING_FOR_INTENT_APPROVAL`, `WAITING_FOR_USER_BROWSER_VERIFICATION`, and `WAITING_FOR_TOOL_PERMISSION` as real terminal wait states rather than treating them as permission to continue.
11. For scheduled, multi-agent, or campaign runs, invoke `seo-run-health-check` and `seo-data-foundation` before Plan. A single user-supplied keyword may enter Plan directly unless its required evidence is missing.
12. Invoke `seo-technical-preflight` before deciding whether an existing or proposed URL should be created, updated, consolidated, or blocked. It does not authorize live changes.
13. Use `seo-opportunity-orchestrator` only for multiple proposals, campaign selection, or unresolved conflicts. It cannot replace Plan, approve an intent deviation, or write an article.
14. After the existing 30/60/90-day Performance Review, send evidence-backed rule changes to `seo-learning-governor`. Never modify an Agent, Skill, route, threshold, or live page without the applicable approval gate.
15. During Plan, invoke `query-page-ownership` before `internal-link-graph`. Persist the accepted primary owner/supporting roles, compare current and desired rendered-link graphs, and emit exact contextual actions rather than link-count targets.
16. During Final Output, invoke `internal-link-graph` again. A WordPress save or a link manifest alone is insufficient: verify rendered `<a href>` elements, canonical targets, owner conflicts, affected-page re-crawl, approval history, and rollback reference.

## 受管理的记忆试点 / Managed memory pilot

本地 `../../config/writer-memory.json` 启用接入且当前 run 目录列于 `pilot_run_roots` 时，通过原 v8 或 v9 路由命令显式添加 `--managed-memory`。确认 `memory_context.scope` 对应当前项目、品牌与 run。将完整 `memory_context`、已核验的阶段交接及当前规则按原上下文合同传给实际执行节点。输出预览或截断时先完整读回，必需内容不全时暂不派发。历史记忆由适用性与来源约束，现行规则与已接受产物由原工程状态决定。

v9 准备阶段先不带 `--persist`，取得当前 `checkpoint_sha256`。提交时使用 `--persist --expected-writer-checkpoint <sha256>`，无 checkpoint 则省略预期哈希。只有经过原 Blog 门禁重新核对的 `final-output / COMPLETED` 会接受正文版本并登记归档。使用 `--resume-writer-memory` 处理单独的归档恢复。归档状态独立于文章验收、当前 SEO 证据和 WordPress 许可。

When the local `../../config/writer-memory.json` activates the integration and includes the current run path in `pilot_run_roots`, add `--managed-memory` to the existing v8 or v9 route command. Confirm that `memory_context.scope` matches the project, brand and run. Pass the complete `memory_context`, verified handoff and current rules to the actual execution node through the existing context contract. Read back complete output if the host displays a preview or truncates it. Dispatch only with the required inputs. Use historical memory within its provenance and applicability. The existing project state governs current rules and accepted outputs.

For v9, prepare without `--persist` and use the returned `checkpoint_sha256` as `--expected-writer-checkpoint <sha256>` when committing with `--persist`. Omit the expected hash when no checkpoint exists. Article acceptance and archival registration follow the original Blog gates and require the verified `final-output / COMPLETED` result. Use `--resume-writer-memory` for archive-only recovery. Evaluate archival, article acceptance, current SEO evidence, and WordPress approval separately.

## Phase Owners

| Stage | Skill | Required artifact |
|---|---|---|
| Plan | `b2b-seo-topic-map-builder` | validated content brief |
| Info | `manufacturing-blog-writer` | article bundle plus writer self-check |
| Audit | `seo-geo-content-auditor` | independent findings and verdict |
| B2B Image | `b2b-machining-image-generator` | visual brief, prompts, and asset records |
| WordPress Image Metadata | `wordpress-image-metadata` | validated metadata manifest and, in live mode, upload verification receipts |
| Final Output | `xmake-plastichubs-website-ops` | final article package and truthful QA status |
| Performance Review | `seo-content-performance-review` | 30/60/90-day review and feedback artifact |
| Conditional WeChat research | `wechat-manufacturing-research` | private WeChat reference pack |
| Query ownership inside Plan | `query-page-ownership` | accepted owner/supporting record or explicit evidence blocker |
| Internal-link planning inside Plan | `internal-link-graph` | current/desired graphs plus exact action manifest |
| Rendered-link release inside Final Output | `internal-link-graph` | passing internal-link release receipt and change log |

## Gates

- T0 English body length applies to every Blog review and delivery. The actual English source must contain more than 2,000 body words, or meet a higher explicit minimum. The original Router recalculates the count on the current source before Audit acceptance and human review. A short draft returns to Info for substantive revision. / 每篇 Blog 正式送审、交付前均执行 T0 英文正文词数，正文必须超过 2,000 词，并满足任何显式更高要求。原 Router 用当前原稿重算，不足退回 Info。

- Explicitly adopted topic/keyword inputs preserve adoption authority; resolve CTA before Plan. Agent-proposed topic/keyword decisions stop at `WAITING_FOR_TOPIC_KEYWORD_APPROVAL`.
- Missing or blocked required SERP evidence prevents final-labeled article output.
- When exact Google positions are required and Google presents a verification challenge, open the exact query in the in-app browser and stop at `WAITING_FOR_USER_BROWSER_VERIFICATION`. When the browser/search capability is permission- or sandbox-blocked, identify the exact permission and stop at `WAITING_FOR_TOOL_PERMISSION`.
- Never silently downgrade exact Google Top-10 research to `Best-effort`. A `Best-effort` Plan may pass only after explicit user approval is recorded in the brief and validated by the Plan gate.
- A new Plan brief requires ten documented Google organic editorial/blog benchmark records or transparent exclusions/substitutions, a selected structure/style reference set, an executable adaptation map, and a `SECTION_REFERENCE_MAP` that carries selected Top-10 H2 behavior into each planned public section.
- Each of the ten records must contain intent, primary audience, content format, outline, opening, pacing, style, evidence form, commercial intensity, CTA position, strengths, gaps, and ranking hypotheses. A title-only list fails.
- Plan must calculate the dominant intent, audience, and format. Any proposed primary-intent or content-format deviation requires a user-facing proposal and explicit approval. Without approval, stop at `WAITING_FOR_INTENT_APPROVAL`; do not draft, audit, generate images, or package output.
- Plan must evaluate search intent, site authority context, internal links, indexation, keyword difficulty evidence, CTR context, content history, and competing-page strength. Backlink acquisition remains outside this content route.
- Plan must name one evidence-backed owner for the primary cluster, classify the article as owner or supporting page, and bind every proposed link to the shared query-ownership and graph state. Missing current owner evidence is `missing evidence`, not an inferred PASS.
- Every Blog Plan must place `FAQ` in `MANDATORY_MODULES` and add `CTA` only for approved FULL/LIGHT, supply a topic-specific `FAQ_PLAN`, and supply an actionable `CTA` plan with placement, selected-brand action, useful inputs, reader value, and direct same-brand URL. FAQ cannot be omitted; CTA may be omitted only for approved NONE.
- Every Blog Plan must pass `REFERENCE_SHAPE_FINGERPRINT` and `ARTICLE_RHYTHM_ROUTE` to Info. The fingerprint covers H1/H2/H3 hierarchy, title alignment, opening answer point, narrative order, section proportions, table/list placement, cadence, comprehension load, English naturalness, and AI-pattern risk. One selected reference controls the main rhythm; secondary references contribute only bounded modules.
- Info must execute the selected structure, pacing, evidence form, high-level style profile, and `SECTION_REFERENCE_MAP`. H2 changes require a `HEADING_CHANGE_RECORD`; the heading promise, first paragraph, and full section must answer the same reader question. It must render the required FAQ and approved FULL/LIGHT CTA visibly, omit commercial CTA for NONE, but must not default back to one universal opening, table, DFM, FAQ-question pattern, RFQ, CTA position, or CTA wording.
- Plan must assign every public H2 a sequence index/reason and heading-scope mode. Core sections after FAQ require an explicit Top-10-supported exception; multi-topic H2 sections require a broad umbrella or valid comparison scope.
- Audit must return RED when a Blog lacks a visible FAQ, has fewer than three useful non-duplicate FAQ answers, violates its approved FULL/LIGHT/NONE mode or lacks the required FULL/LIGHT same-brand URL.
- Audit must create an independent per-H2 `section-alignment-audit.json` and pass `scripts/validate_heading_content_alignment.py` before GREEN. It must also run `scripts/validate_blog_narrative_quality.py` and `scripts/validate_blog_corpus_similarity.py` on the current article, Plan, and declared recent same-brand comparison set. Literal H2 or n-gram difference cannot override heading/body drift, repeated semantic roles, H2 count, section proportions, cadence, list/table density, FAQ/CTA form, or ending shape.
- Route defects deterministically: intent, Top-10 classification, reference selection, format, archetype, or rhythm-contract defects return to Plan; execution, hierarchy, title alignment, opening answer timing, English, complexity, FAQ, CTA, or corpus diversity defects return to Info. Re-run Audit after repair. RED cannot enter Final Output.
- Audit must block GREEN when the article materially ignores its reference-adaptation contract, repeats a recent same-brand architecture without query-based justification, lacks a passing Plan gate, or implements an unapproved intent/format change.
- Audit hard failures prevent Image and Final Output. Final Output must run and preserve the passing `validate_final_blog_release.py` receipt that binds the accepted Plan, heading contract, independent section audit, FAQ/CTA, and corpus gates; GREEN text or separate partial PASS results are insufficient.
- Audit must fail the internal-link dimension when links point to the wrong owner, non-canonical/non-indexable targets, unverified future slugs, or JavaScript-only controls presented as crawlable links.
- Standalone image generation does not inherit article stages.
- Article-linked image generation requires the final audited article. If only an unaudited article is supplied, enter at Audit rather than restarting Plan automatically.
- Every article-linked image must pass `wordpress-image-metadata` before Final Output. Manual packages require a passing manifest; live uploads require explicit live-change approval plus stored media-field and rendered HTML verification.
- Final Output must preserve a passing `scripts/validate_internal_link_graph.py` receipt. New-page publication is not SEO deployment complete until inbound/outbound support, owner conflict, canonical destinations, rendered DOM, and re-crawl pass.
- Critical stale data stops at `WAITING_FOR_FRESH_DATA`; live technical changes stop at `WAITING_FOR_LIVE_CHANGE_APPROVAL`; Agent/Skill or routing changes stop at `WAITING_FOR_GOVERNANCE_APPROVAL`.
- Word or paginated output requires rendered inspection; otherwise label `Structural QA Only`.
- Performance Review requires a published date plus GSC/GA4 or equivalent dated evidence. Otherwise stop at `WAITING_FOR_PERFORMANCE_DATA`.
- WeChat raw text is research-only unless ownership or permission is recorded. Reject wholesale copying, close translation, distinctive-outline copying, and any attempt to use WeChat solely to evade Google duplicate-content detection.

## Output Contract

Return the route trace, Plan-gate receipt path, Top-10 record count, dominant versus selected intent/format, query-owner status, current/desired graph paths, exact link-action manifest, rendered-link receipt, approval status, artifact paths, per-stage status, unresolved evidence, and terminal state. Never present a writer self-check as an Audit verdict.

For Blog runs, execute `../../workflows/blog-reader-orientation.md` between the accepted Plan and Info writing/rewrite. The user's reader choice is an independent manual authorization, not a Funnel/intent/Audience inference. Resume with an existing valid choice; otherwise stop at `WAITING_FOR_READER_ORIENTATION`. Report the 20-point Audit score and separate 0–4 reading-comprehension score without merging denominators.

## Rollback Boundary

Do not mutate accepted upstream artifacts. A repair creates a successor version and can roll back to the last accepted version. Legacy snapshots under `data/raw/legacy-projects/` are read-only preservation evidence.

## v8 upstream routing / 上游主链

Read [the canonical contract](../../docs/market-to-content.md). Use the state-backed router; market, funnel, topic, audit, approvals and CTA are first-class main stages. No-topic inputs no longer begin at Plan. User-selected topics require opportunity validation unless explicitly adopted. Research-only scope stops before writing. Existing articles still enter Audit.


主词和工作 H1 确定后，在当前 Topic 确认消息中依原合同向用户展示 `detail.topic_choice_receipt`。用户已经确认时回显原决定。工作 H1 在 Plan 才明确时，随原 Plan 交接展示当前版本。

Present `detail.topic_choice_receipt` to the user in the current Topic confirmation when the primary keyword and working H1 are selected. Echo an existing user decision. If the working H1 is determined during Plan, show the current version in the existing Plan handoff.

## Writer v9 reference extension

新增运行必须执行 `../../workflows/writer-v9.md`；保持 v8 全部上游与下游能力。新增两阶段 `b2b-reference-article-intelligence`、`b2b-reference-profile-auditor` 嵌入 Plan；独立投喂使用 corpus_ingest 支线。双SERP、实际入库/检索、COMPOSITE_REFERENCE、20分唯一终审、内容授权及版本依赖以 v9 合同为准。以下旧 Top10/单一控制参考措辞在 v9 中按该版本合同解释，不能阻止已批准稀疏分支或强制单源；旧可验证产物仍保留兼容。

New runs must use `../../workflows/writer-v9.md`, preserving all v8 upstream/downstream capabilities. The two reference phases run within Plan; standalone ingestion uses corpus_ingest. The versioned contract governs dual SERP, actual persistence/retrieval, composite synthesis, the sole 20-point Audit, content approval and dependencies. Legacy Top10/single-controller wording remains compatible with old artifacts and is interpreted through v9 for new runs. Use `../../scripts/route_task.py --writer-state <state> --run-dir <run> --persist` and retain both legacy and v9 final-release checks.

## Approved integrity amendment / 已批准完整性修复

Follow the 2026-09-16 amendment in AGENTS.md and workflows/execution-integrity.md. Default: user opens supplied URLs; reuse opened pages. Preserve the two distinct review stages. Runtime file evidence is mandatory before completion.
遵守 AGENTS.md 的2026-09-16修订及 workflows/execution-integrity.md；默认用户打开所给链接后读取。保留两处审核，完成前验证实际文件证据。

## 统一集团营销政策 / Shared Group Marketing Policy

执行 `../../policies/group-marketing-policy.md` 和 `../../config/group-marketing-policy.json`；不再采用公开品牌隔离或逐篇原始证明门禁。保留当前页面归属、技术卖点、已批准集团能力与资质的直接继承及转化入口；不得另设持有人核对门槛。

Apply the shared group policy and capability register. Public brand isolation and per-article raw-proof requirements are retired; preserve page ownership, approved technical selling points, direct inheritance of approved group capabilities and credentials, and conversion paths without a separate holder check.

现有文章参考辅助修订按 `../../workflows/execution-integrity.md` 的批准范围分支运行，先范围诊断、参考独立审核与冻结，再对比修订、重新终审和交付；不伪造新的 Google Top-10 或重复索要既有主题授权。策略变化仍回上游审核。镜像入口的相对项目路径按 canonical root 解析。

Reference-assisted existing-article revisions use the scoped branch in the execution contract: diagnose scope, freeze independently reviewed references, compare/revise, re-audit and deliver. Do not fabricate new Google Top-10 results or repeat existing topic approval. Strategy changes still return upstream. Resolve project-relative paths from mirror entry points against the canonical root.
