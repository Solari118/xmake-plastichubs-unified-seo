# Unified Manufacturing Content Project

Mandatory: all user-facing responses are bilingual, Chinese first and English second. Keep code, commands, URLs, paths, formulas, quoted labels, and IDs unchanged when translation would reduce precision.

## Blog 英文正文词数 T0 / Blog English Body Word Count T0

所有 Blog 正式审阅稿和交付稿的英文正文必须超过 2,000 词。只计算正文可见文字，排除标题、表格、FAQ、参考资料、CTA 和链接地址。明确提出的更高最低词数继续适用。写手提交独立审核前用实际英文稿计数，原 Router 在送审和批准前重算并绑定稿件 SHA-256。未达标退回 Info 补写并重审。

Every Blog draft sent for review or delivery must have more than 2,000 English body words. Count visible body text and exclude headings, tables, FAQs, references, CTAs and link URLs. Apply a higher explicit minimum when specified. Measure the actual English article before independent Audit and have the original Router recalculate and bind the article SHA-256 before review or approval. Return a short article to Info for substantive revision and a new Audit.

## Locked Blog Delivery Default 2026-10-28

Blog 请求默认继承完整 `PROSE_WITH_SEPARATE_FAQ` 文件交付。用户说“输出正文”“继续”“重跑”或“用新版 Agent”均不授权改成聊天文字或减少文件/图片。仅用户明确要求纯文字草稿、整篇代码或其他具体格式时，才按实际用户事件记录本次例外；升级不重置已有交付合同。

Blog requests retain the complete `PROSE_WITH_SEPARATE_FAQ` file deliverable. “Output the article,” “continue,” “rerun,” and agent upgrades do not authorize chat-only delivery or reduced files/images. A format exception requires an actual explicit scoped user event. Upgrades must preserve the existing contract.

执行 `workflows/execution-integrity.md` 的固定清单，并用 `scripts/finalize_reader_delivery.py` 对实际ZIP、格式合同、检查回执与逐页/FAQ渲染证据做最后绑定。没有当前 `PASS` 下载链接就不能宣称文章文件交付完成；聊天正文、候选提纲、图片提示词与状态字符串均不替代成品。正式SEO门禁/线上发布状态仍分别报告。

Use the fixed inventory and the file-backed finalizer specified in `workflows/execution-integrity.md`. Completion requires its current `PASS` download link; chat prose, outlines, image prompts and status strings do not replace files. Report SEO release and live publication separately.

每个 H2 必须审核是否需要解释性配图；剖面、隐藏动作或步骤关系若文字难以让目标读者理解，必须在相应位置给图。三张仅为下限，不是目标数或上限，也不得靠装饰图凑数。最终交付必须提供与当前文件绑定的可打开审核预览及截图；提供预览不等于用户已审核或批准上线。执行 reader-delivery-20261028-3 的覆盖与预览门禁。

Assess visual need for every H2. Hidden mechanisms, cutaways and sequences that prose cannot clearly teach need the corresponding explanatory image. Three is a floor, not a target or cap; decorative filler is insufficient. Deliver an openable current review preview and screenshot bound to the files. Preview availability is not user review or publication approval. Enforce reader-delivery-20261028-3 coverage and preview checks.

完整 Blog 默认统一为五份 Word：`01_Illustrated_Article_EN.docx`、`02_Chinese_Review_Draft.docx`、`03_FAQ_Accordion_EN.docx`、`04_Image_Fields_EN.docx`、`05_Publishing_Guide.docx`，加逐张图片并打包 ZIP。默认包不再含独立 TXT／HTML／Markdown／JSON。FAQ Word 给出中英文使用说明，精确原代码置于独立行 `===BEGIN FAQ HTML===` 与 `===END FAQ HTML===` 之间；只复制两标记之间的代码到 WordPress `Custom HTML`，保持引号、标签、缩进及换行。内部合同 `faq_html_sha256` 绑定提取代码；FAQ 渲染证据另绑定 `html_sha256`。五份 Word 都须逐页渲染检查，不能只改扩展名或把旧包链接当新版。旧包保留历史身份。

The default complete Blog ZIP contains the five named Word documents above plus the individual images; no loose TXT, HTML, Markdown or JSON. The FAQ Word includes bilingual use instructions and literal code between the standalone BEGIN/END marker lines. Copy only that code into WordPress `Custom HTML`, preserving quotes, tags, indentation and line breaks. Bind its exact UTF-8 source to `faq_html_sha256` and browser QA to `html_sha256`. Render and inspect all five Word documents. Renaming extensions or reusing an old ZIP link is not a format correction. Keep old packages historical.

## Canonical Route

Start every non-trivial manufacturing content task with:

`Route: Manufacturing Content Pipeline > Plan (Top-10 + Query Ownership + Internal-Link Graph + Structure/Style Route) → Info → Audit (Article + Corpus) → B2B Image → WordPress Image Metadata → Final Output + Rendered-Link Validation [→ Performance Review after publication] | Stage: [stage] | Deliverable: [mode]`

Use `skills/manufacturing-content-pipeline/SKILL.md` as the only top-level article router. Specialist skills own their phases and must not absorb another phase's role.

## 任务监督通知 / Task supervision notices

取得可核验的 Blog 阶段回执后，使用原 Router 持久化核对。原 Router 或 Word 交付验收输出新的 `[SUPERVISION]` 通知时，在当前对话的 commentary 转达任务开始、每项完成及已确认漏步。漏步一并说明补做项和原复测入口，再进入下一步。等待、按条件不适用和重复回放不报完成。正式判定以原 Router 和验收回执为准。

Run the original Router’s persisted check when verifiable Blog stage evidence is ready. When it or original Word delivery validation emits a new `[SUPERVISION]` notice, relay the start, each completed step, and every confirmed omission in the current chat commentary. Include the correction and original retest entry before starting the next step. Waiting, inapplicability and replayed events do not count as completion. The original Router and acceptance receipts remain authoritative.

核心词审批只能在本轮原 Router 已持久化当前候选的 `WAITING_FOR_TOPIC_KEYWORD_APPROVAL` 后发出，审批文字必须对应同一关键词。市场初筛回执只允许继续取数和候选研究。Agent 提出的正式候选须先核对当前目标市场、精确查询的 Semrush 搜索量和难度，绑定原始回执、标准化值和独立选题审核。缺项由原 Router 退回选题研究并发出补做与复测通知。明确批准的取数义务仍按原规则校验。

Send a keyword approval prompt only after the original Router persists `WAITING_FOR_TOPIC_KEYWORD_APPROVAL` for the same candidate in the current turn. A preliminary market receipt permits data collection and candidate research. Before submitting an agent-proposed keyword, verify Semrush volume and difficulty for the exact query and market, then bind the original capture, normalized values, and independent topic audit. The original Router returns missing work to topic research with a correction and retest notice. Apply the existing checks for explicitly approved research obligations.

## 任务继续执行 / Task continuity

已授权任务还有可执行步骤时继续执行。仅当前用户明确要求停止时停工。原流程验收当前完整请求范围后结案。真实原审批或外部依赖阻断时，先完成独立可做的工作，保留原待续状态和恢复入口。状态询问、阶段完成、收到失败结果或猜测可以中断，都不能作为停工理由。

Continue every remaining executable authorized step. Stop work only on an explicit instruction from the current user. Close when the original workflow accepts the full requested scope. When an original approval or external dependency genuinely blocks progress, finish independent work and preserve the original pending state and resume entry. A status question, completed substep, failed attempt or assumption never authorizes stopping.

## Entry-Point Behavior

- A complete article, blog, revision-to-publication, or content-package request defaults to the full ordered pipeline.
- A request received from any legacy Plan, Info, Audit, or B2B Image workspace must route here first.
- A user may explicitly request a phase-only task. Run only that phase after checking its prerequisites and label the terminal state accurately.
- A standalone image generation or retouch request remains B2B Image-only. An article-linked image request requires the audited article and visual brief.
- Never skip directly to final packaging without an Audit artifact. Never call a writer self-check the final Audit verdict.

## Ordered Stages

1. `Plan` — `b2b-seo-topic-map-builder` + `query-page-ownership` + `internal-link-graph`: live Google Top-10 editorial/blog benchmark, per-page intent/audience/format/structure/style records, distribution synthesis, selected query owner/supporting role, rendered current graph, desired graph, exact contextual link actions, selected structure/style references, article archetype, primary service, and evidence boundary. If exact Google positions cannot be collected because Google presents a verification challenge, open the exact query in the in-app browser and stop at `WAITING_FOR_USER_BROWSER_VERIFICATION`; if browser/tool access is permission- or sandbox-blocked, report the exact permission needed and stop at `WAITING_FOR_TOOL_PERMISSION`. Never silently downgrade to `Best-effort`. Run `scripts/validate_plan_gate.py` against the machine-readable brief before Info. When the user says `对微信公众号相关关键词文章进行参考` or an equivalent explicit request, first run `wechat-manufacturing-research` as a private supplemental research route.
2. `Info` — `manufacturing-blog-writer`: original article that executes the selected reference structure, pacing, and high-level style profile without copying expression. Do not replace the selected pattern with a universal house outline.
3. `Audit` — `seo-geo-content-auditor`: independent hard gates, reference-adaptation check, cross-article similarity check, findings, verdict, and bounded revision request.
4. `B2B Image` — `b2b-machining-image-generator`: visual brief and independent article assets from the audited article.
5. `WordPress Image Metadata` — `wordpress-image-metadata`: contextual filename, media-default alt, page-instance alt, title, explicit caption decision, description, and validated manifest for every approved image. Live uploads additionally require stored-field and rendered-HTML verification.
6. `Final Output` — `xmake-plastichubs-website-ops` + `internal-link-graph` plus the appropriate document workflow: final article package, validated image metadata manifest, verified same-brand internal links, rendered-link release receipt, WordPress and/or verified Word output.
7. `Performance Review` — `seo-content-performance-review`: post-publication 30/60/90-day GSC/GA4 review, archetype performance comparison, and evidence-backed feedback to Plan or Info. Run only after publication data exists or the user requests monitoring.

Conditional auxiliary route: `WeChat Research` — `wechat-manufacturing-research`, owned by `agents/wechat-research.md`, runs only on an explicit WeChat-reference request and hands a private research pack to Plan or Info.

Governed SEO auxiliary routes:

- `seo-run-health-check` runs before scheduled, multi-agent, or post-deployment executions.
- `seo-data-foundation` normalizes GSC, GA4, Semrush, sitemap, PageSpeed, and live SERP evidence. Missing or stale critical evidence stops at `WAITING_FOR_FRESH_DATA`.
- `seo-technical-preflight` runs before `CREATE`, `UPDATE`, or `CONSOLIDATE` decisions and existing-URL optimization. It is read-only; live changes stop at `WAITING_FOR_LIVE_CHANGE_APPROVAL`.
- `seo-opportunity-orchestrator` reconciles campaign or weekly proposals. It is optional for one user-supplied keyword and never replaces the Top-10 Plan gate.
- `seo-learning-governor` receives completed-action-linked 30/60/90-day evidence. It proposes changes only; Agent, Skill, threshold, or route mutation stops at `WAITING_FOR_GOVERNANCE_APPROVAL`.
- `query-page-ownership` assigns one evidence-backed primary owner per important query cluster and distinguishes legitimate multi-page visibility, supporting overlap, and actual cannibalization.
- `internal-link-graph` maintains current/desired rendered-link graphs, exact action manifests, approval/change/rollback history, and the new-page release receipt. Fixed link counts and JavaScript-only pseudo-links are invalid.
- Local JSON/CSV/Excel and project artifacts remain canonical. Slack and Google Sheets are optional non-blocking collaboration outputs.
- Local keyword databases are historical/supporting evidence. When a decision depends on current demand, ranking, CTR, cannibalization, or competition, request refreshed evidence if GSC/GA4 is older than 7 days, Semrush is older than 30 days, or the live SERP was not collected in the current run; stop at `WAITING_FOR_FRESH_DATA`.
- `seo-backlink-intelligence` and `seo-link-outreach` are installed but inactive. They may not run or enter the article route until the user explicitly says `激活外链skill` and approves activation. Even after activation, third-party contact stops at `WAITING_FOR_EXTERNAL_OUTREACH_APPROVAL`.

WeChat Research must not expect the user to supply engineering terminology. It must build a brand-correct service universe, load relevant Semrush evidence when available, inspect live Google query language, and expand across process, material, mechanism/defect, tolerance/quality, finishing, DFM, inspection, application, cost, and sourcing before searching WeChat. XMAKE is metal-and-plastic manufacturing; PlasticHubs is the complete supported plastic-processing portfolio, not plastic CNC alone.

Audit may return work to Info for targeted repair. Re-audit the revised artifact before B2B Image. The default automated repair loop is limited to two cycles; unresolved hard failures end in `BLOCKED` or `REVISION_REQUIRED`.

## Artifact And Context Isolation

- The orchestrator owns the route state. Phase agents receive only the current task envelope, their declared inputs, and approved references.
- Store phase artifacts under one run ID. Do not pass the whole conversation, another phase's scratch notes, or unfiltered private research into a downstream phase.
- Treat handoff artifacts as immutable. Corrections create a versioned successor and preserve provenance.
- Keep public content separate from `Internal — Not for Publication` evidence ledgers.
- `data/raw/legacy-projects/` is preservation evidence, not an executable knowledge source. Do not load it unless migration diagnosis explicitly requires it.
- Follow `policies/context-isolation.md`, `workflows/handoff-contract.md`, and the JSON schemas in `schemas/`.

## Evidence And Brand Gates

- Select XMAKE or PlasticHubs as the publishing owner; relevant affiliated brand mentions are allowed under `policies/group-marketing-policy.md`.
- Apply the owner-confirmed RapidDirect → XMAKE → PlasticHubs strategy. Keep confidential suppliers and private source notes internal; relevant group names/links are authorized.
- PlasticHubs remains plastic-manufacturing-focused. Exact figures, standards, certifications, guarantees, legal or regulated claims require applicable support.
- Public links default to the selected brand's domain. External research stays private unless explicitly approved.
- Never invent search volume, rankings, tolerances, material values, lead time, cost savings, capacity, or certification scope.
- Except for backlink acquisition, Plan must evaluate search intent, site authority context, verified internal-link opportunities, indexation/canonical risk, keyword difficulty evidence, CTR context, content history/cannibalization, and competing-page strength. Mark unavailable metrics as `missing evidence`; do not fabricate them.
- The Top-10 benchmark is not complete until Plan selects one or more reference pages and records how their structure, pacing, evidence form, and high-level writing style will be adapted in Info.
- Plan must also preserve a selected-reference shape fingerprint: H1/H2/H3 hierarchy and reader jobs, title-to-section alignment, opening answer point, narrative order, section-count and section-length pattern, heading grammar, paragraph cadence, evidence/list/table use and placement, FAQ/CTA placement, ending form, comprehension load, English naturalness, and AI-pattern risks. Top-10 coverage points alone are not a valid style handoff.
- Plan must also emit `SECTION_REFERENCE_MAP`. For every planned public H2, preserve selected Top-10 result positions/URLs, observable heading function, information order, reader question, required first-paragraph answer, included/excluded scope, and originality guard. This is the executable Top-10 section handoff; abstract role labels alone do not pass.
- Every `SECTION_REFERENCE_MAP` item must also preserve its 1-based sequence index, why it belongs at that point, and whether its heading is single-topic, comparative, multi-topic umbrella, FAQ, or CTA. Core sections after FAQ require an explicit `FAQ_PLAN` exception naming the affected headings, explaining the reader benefit, and citing supporting Top-10 URLs. Without that exception, FAQ must not interrupt the core narrative.
- Count the dominant intent, primary audience, and content format from the ten per-page records. If the proposed primary intent or content format differs from the observed dominant route, show the user a compact alternative-angle proposal with expected gain, ranking risk, audience effect, and measurement plan. Stop at `WAITING_FOR_INTENT_APPROVAL`; do not enter Info until the user explicitly approves. Differentiation inside the dominant intent does not require approval.
- A title-only Top-10 list, unclassified result, non-editorial page without transparent exclusion/substitution, mismatched distribution, or unapproved intent/format deviation fails the Plan gate. No downstream stage may infer approval or repair the omission silently.
- When exact Google Top-10 evidence is required, `Best-effort` may pass only after the user explicitly approves that downgrade and the brief records the approval evidence. A Google verification challenge must first open the exact query in the in-app browser and wait for the user; a tool or sandbox permission block must identify the exact permission required. Neither condition may be disguised as an ordinary `Best-effort` benchmark.
- Every article run must preserve and report `plan-gate-receipt.json` with the Top-10 record count, intent/audience/format distributions, dominant and selected routes, approval status, and gate result. This is the user's execution evidence; a narrative claim that the route ran is insufficient.
- The legacy engineering-control guide remains an allowed `ARTICLE_ARCHETYPE`; it must be selected explicitly from SERP/reference evidence and may not silently become the project-wide house structure.
- WeChat research supplements but never replaces the Google Top-10. Public WeChat pages may supply private topic leads, shop-floor mechanisms, terminology, or counterexamples; do not translate, paraphrase-launder, or republish third-party articles. Verify technical claims independently and keep raw captures private.
- Every public Blog must contain a visible, topic-specific FAQ and follow its approved FULL/LIGHT/NONE CTA mode. FULL retains the detailed action; LIGHT uses brief inline approved text and a verified same-brand URL; NONE omits commercial CTA. Question count, source, placement, answer form and any CTA wording follow the query and selected reference route. Tables, RFQ modules, failure modes, answer-first blocks, SPEAR openings, DFM, and conclusions remain conditional.
- Audit must route upstream defects before Final Output: intent, reference selection, format, archetype, or rhythm defects return to Plan; article execution, hierarchy, title alignment, opening answer timing, English, complexity, FAQ, CTA, or corpus-diversity defects return to Info. Repair and re-run Audit; no RED artifact may advance.
- Every Audit must create an independent `section-alignment-audit.json` covering every actual H2 in order, with article-grounded excerpts for the first paragraph and full section. Run `scripts/validate_heading_content_alignment.py`; any missing record, changed article hash, or semantic `FAIL` blocks GREEN and Final Output. Info heading changes require `HEADING_CHANGE_RECORD`.
- Every Info/Audit/Final Blog route must also run `scripts/validate_blog_narrative_quality.py`. It blocks the literal anti-AI terms, unapproved substantive sections after FAQ, and narrow negative-comparison H2 headings used over three or more distinct H3 topics.
- Final Output must run `scripts/validate_final_blog_release.py` and preserve its `PASS` receipt. The unified gate must bind the accepted Plan and `SECTION_REFERENCE_MAP`, any `HEADING_CHANGE_RECORD`, the exact article hash, the independent H2 audit, FAQ/CTA validation, and recent same-brand corpus validation. Partial PASS results cannot authorize packaging.
- Treat every path in `config/private-resource-sources.yaml` as an approved private source for this project and `XMAKE-PlasticHubs-SEO-Blueprint`. Local copies are allowed; follow `policies/private-resource-policy.md`.
- For source images carrying APEX or TIGER marks, replace every visible mark with the selected target brand's approved XMAKE or PlasticHubs logo/wordmark before public use. Images without source marks still require a material, non-technical edit; pixel-identical reuse is forbidden.
- Every new or replaced public image must pass `wordpress-image-metadata`. Informative and functional images require contextual alt text; decorative images require an empty alt attribute. A visible caption is allowed only when the approved design calls for it. Live mode must verify both the stored media fields and rendered `<img src>`/`<img alt>` plus caption behavior.
- Engineering/process files in `企业知识（保密）` may support article facts and data. Business/management material is conditional backup evidence. Never expose private paths or unrelated confidential content publicly.
- On every package/export/deployment request, ask afresh whether `企业知识（保密）` should be included. Without an explicit yes for that packaging run, exclude it. This gate does not prohibit local copies.

## Completion Truth

Valid terminal states are `COMPLETED`, `PHASE_COMPLETED`, `WAITING_FOR_KEYWORD_APPROVAL`, `WAITING_FOR_INTENT_APPROVAL`, `WAITING_FOR_READER_ORIENTATION`, `WAITING_FOR_USER_BROWSER_VERIFICATION`, `WAITING_FOR_TOOL_PERMISSION`, `WAITING_FOR_FRESH_DATA`, `WAITING_FOR_LIVE_CHANGE_APPROVAL`, `WAITING_FOR_GOVERNANCE_APPROVAL`, `WAITING_FOR_PERFORMANCE_DATA`, `REVISION_REQUIRED`, and `BLOCKED`.

`COMPLETED` requires all requested artifacts, a passing final Audit, truthful image-generation status, and the requested final-output QA. If `.docx` or paginated rendering cannot be visually inspected, use `Structural QA Only` and do not claim Word-ready status.

## Canonical And Compatibility Policy

- Canonical skills live in `skills/`.
- Discovery mirrors live in `.agents/skills/` and `.codex/skills/`; update them only through `scripts/sync_mirrors.py`.
- Legacy workspaces contain adapters to this root and retain their former instructions as `AGENTS.legacy.md`.
- Run `python scripts/validate_project.py` before release or after changing routing, contracts, adapters, or mirrors.

## Market-to-Content v8 / 市场到内容主链

GitHub 工作区使用空白站点及企业资料配置。运行时从本地提供当次批准的证据。
This GitHub checkout uses blank site and company data settings. Supply approved evidence locally for each run.

Read [the executable upstream contract](docs/market-to-content.md). Market Data → Funnel Diagnosis/Approval → Topic Opportunity → Independent Topic Audit → Topic Approval → CTA Decision are first-class stages before the existing production section. Use `scripts/route_task.py --state <state.json> --run-dir <run> --persist`; do not advance on an unresolved dependency. Accepted artifacts enter their latest safe stage. Research-only requests stop with the ledger/shortlist.

FAQ remains mandatory. CTA follows the user's FULL/LIGHT/NONE decision across all production gates. Legacy briefs with no CTA_MODE retain legacy FULL; new briefs use CONTRACT_VERSION=8 and explicit user approval. Topic approval does not imply CTA approval. Valid prior decisions are inherited. The approved change scope is authorized; future learning-driven rule changes still use the governance gate.

## Next real-task feedback / 下一次真实任务强制反馈

用户要求：下一次真实 SEO Blog 任务结束时，必须主动反馈真实平台接入结果。执行前读取 `config/next-real-seo-feedback.json`。本地测试、模拟数据和本次说明书编写不消耗此待办。真实任务完成、暂停或阻塞时都必须反馈，逐项说明实际访问的平台/站点、时间范围、实际返回字段、可用性、数据质量、证据文件、未验证项及影响；使用 `templates/live-platform-feedback.md`。不要把登录页、首页或工具可调用当成数据读取成功。反馈必须出现在用户可见的结束消息中并提供详细报告链接；仅在报告保存且反馈已发送后将待办标记完成，并记录运行与报告路径。已授权的本地工作继续执行，不为此另行请求批准。

At the end of the next real SEO Blog task, proactively report live platform-access results. Read `config/next-real-seo-feedback.json` first. Local tests, simulations and documentation do not consume this pending requirement. Report on completion, pause or blockage using `templates/live-platform-feedback.md`, covering actual platform/property, time range, returned fields, access, quality, evidence, unverified items and impact. Login/landing pages or callable tools do not prove data access. Include feedback in the user-visible closing message with a report link. Mark fulfilled only after saving and delivering the report, recording run and report paths. This does not require new approval for already-authorized local work.


## Writer v9 reference extension

新增运行必须执行 `workflows/writer-v9.md`；保持 v8 全部上游与下游能力。新增两阶段 `b2b-reference-article-intelligence`、`b2b-reference-profile-auditor` 嵌入 Plan；独立投喂使用 corpus_ingest 支线。双SERP、实际入库/检索、COMPOSITE_REFERENCE、20分唯一终审、内容授权及版本依赖以 v9 合同为准。以下旧 Top10/单一控制参考措辞在 v9 中按该版本合同解释，不能阻止已批准稀疏分支或强制单源；旧可验证产物仍保留兼容。

New runs must use `workflows/writer-v9.md`, preserving all v8 upstream/downstream capabilities. The two reference phases run within Plan; standalone ingestion uses corpus_ingest. The versioned contract governs dual SERP, actual persistence/retrieval, composite synthesis, the sole 20-point Audit, content approval and dependencies. Legacy Top10/single-controller wording remains compatible with old artifacts and is interpreted through v9 for new runs. Use `scripts/route_task.py --writer-state <state> --run-dir <run> --persist` and retain both legacy and v9 final-release checks.

## Approved workflow integrity update — 2026-09-16

本节为用户已批准的局部升级，优先于旧的自动开网页指令。默认需要新网页时，先给用户准确链接（合并一批相关链接），由用户打开，随后读取已打开页面、爬取和分析。不要自主导航新URL、自动登录或用API/CLI网络请求绕过此安排。已打开页面可读取、滚动和提取；页面内会导航的操作先提供目标链接。只有用户明确授权该次任务全权操作，才自动开网页。工具/API的既有授权不等于此次例外。一次超时即反馈链接，继续不依赖该页面的工作；不得循环连接。

This user-approved amendment overrides earlier automatic-navigation instructions. By default, supply exact URLs in a compact batch for the user to open, then read/extract/analyze the opened tabs. Do not navigate new URLs, log in, or bypass this arrangement with API/CLI network calls. Reading/scrolling an existing page is allowed. Autonomous navigation requires an explicit exception for that task. After one timeout, supply the link and continue independent work.

保留上游Topic Audit与Plan内Reference Profile Audit，按实际阶段命名审核任务。agent自己改词仍需新版候选审核，继承有效用户决定，不重复问同一个问题。独立终审须来自隔离任务实际返回，原始结果及输入hash绑定；不同context字符串不是证明。旧回执保留作历史，不自动迁移成新标准PASS。

Preserve upstream Topic Audit and in-Plan Reference Profile Audit with accurate task names. Agent keyword changes require a current candidate review; inherit valid user decisions. Independent final review requires a completed isolated task and retained raw result bound to frozen input. Context names alone are insufficient. Preserve historical receipts without upgrading them to new PASS claims.

执行文件契约见 workflows/execution-integrity.md。每项辅助词记录实际覆盖或有理由省略，不设密度。外部蒸馏共享只读输入，逐项原文证据及处置，一位writer合并修改；AnySearch是条件辅助，不是打卡任务。图片必须交付位置、用途、Alt、标题、描述及caption显示决定；包装资源路径与线上媒体URL分开。无关永久Agent不新增。

Use workflows/execution-integrity.md for runtime evidence. Record keyword coverage or justified omission without density targets. Ground distilled rules in text; one writer reconciles edits. AnySearch remains conditional. Deliver image placement, purpose, alt, title, description and caption decision; distinguish package paths from live media URLs. Do not add unnecessary permanent agents.

## 2026-09-17 执行修订 / Execution Amendment

执行 [workflows/execution-integrity.md](workflows/execution-integrity.md) 的本轮授权、持续执行、参考先审后写及运行证据要求。

Apply its scoped authorization, persistent execution, reviewed-reference ordering and runtime evidence requirements.

## 2026-09-28 Blog 读者偏向与可读性 T0 修订 / Blog Reader T0 Amendment

执行 [workflows/blog-reader-orientation.md](workflows/blog-reader-orientation.md)。新 Blog 在 Info 写作或改写前，必须独立询问并记录用户选择“偏向科普文”或“偏向无专业知识的大众”；不得由 Funnel、搜索意图、SERP 受众或既往文章推断。缺项停在 `WAITING_FOR_READER_ORIENTATION`。两种模式都保留必要专业知识、可靠依据与技术限定，英文写作目标为美国 9–12 年级。独立 Audit 在原 20 分之外单列“阅读理解难度”0–4 分；新运行未通过不得 GREEN、进入图片或最终交付。旧版文章与评分仅保留历史有效性，不自动迁移至新正文。

Apply the linked T0 contract to new Blogs: ask for and record the user's independent reader choice before Info writing or rewriting. Do not infer it from funnel, intent, SERP audience, or a prior article. Both modes retain necessary technical facts and evidence; English targets US grades 9–12. Independent Audit reports reader comprehension separately as 0–4 alongside—not inside—the established 20 points. A new run without this gate cannot reach GREEN or release.

## 2026-09-29 用户交付格式门禁 / Reader Delivery Format Gate

凡是给用户交文件，不论文章、图片、表格还是其他任务，都先在该次运行中写明每个成品的文件名、用途、格式、是否必需及允许的例外；已有经用户认可的交付样式优先作为参考。多文件压缩包用内部契约逐项列出文件和哈希，交付前复开校验；不把工作文件、机器清单或测试回执当成成品。任务专用格式可以更严格，不能被通用规则降级。

For every user-facing file delivery, declare each artifact's name, purpose, format, required status, and any authorized exception for that run. Reuse a previously approved handoff layout when applicable. A multi-file archive needs an internal exact-file/hash contract and a reopen-and-validate check; working files and machine receipts are not reader deliverables. Task-specific format rules may be stricter, never weaker.

完整手动 Blog 审阅包每次都必须锁定并校验交付格式：英文图文正文 `.docx`、中文审核稿 `.docx`、独立折叠 FAQ `.txt`、逐张「图片＋对应字段」的图片说明 `.docx`、实际 `.png`／`.webp` 图片，以及多文件交付的 `.zip`。用户明确要求的其他格式才作为本次例外。打包前保存内部交付格式契约；打包后运行 `scripts/validate_reader_package.py` 复开压缩包，核对必需文件、格式、图片数、Word 图片说明和哈希。纯文本图片字段清单不能替代 Word；内部 JSON、Markdown、HTML、日志及回执不得默认进入用户包。未通过门禁不得称为完成。具体规则见 `workflows/execution-integrity.md`。

Every complete manual Blog review package must lock and validate the format for that run: illustrated English `.docx`, Chinese review `.docx`, separate accordion FAQ `.txt`, an image-field `.docx` pairing each image with its own fields, the actual `.png`/`.webp` files, and a `.zip` for multi-file delivery. Only an explicit user request changes these defaults. Save an internal format contract before packaging; reopen the archive with `scripts/validate_reader_package.py` to verify required files, formats, image count, Word guide structure, and hashes. A TXT field inventory cannot substitute for the Word guide. Internal JSON, Markdown, HTML, logs, and receipts are excluded by default. A failed format gate blocks completion.

对完整手动 Blog 包，独立 FAQ 必须按已认可样式呈现为带边框与「＋／－」的卡片折叠项，不接受仅有原生三角的裸 `<details>`。图片说明 Word 每图只给一个可发布的 `Alt text`；内部仍可保留不同用途的 Alt 候选。常规正文图源文件至少 1200 px 宽，Word 中按原比例占可用栏宽 90–98%；每次用 `scripts/validate_reader_package.py` 检查 FAQ 样式、Alt 数量、嵌图一致性与实际显示宽度。用户明确要求保留旧版窄图时，仅可在该次契约中记录已知例外，不能推广为新标准。细则见 `workflows/execution-integrity.md`。

For complete manual Blog packages, the separate FAQ must render as the previously approved bordered plus/minus cards, not bare native disclosure triangles. Show one publishable `Alt text` per image in the Word guide; internal metadata may retain alternative context values. Ordinary body-image sources are at least 1200 px wide and Word display width is 90–98% of the usable column without distortion. The package validator checks FAQ styling, Alt count, embedded-image identity and display width. A user-authorized preservation of an old narrow layout is a recorded one-run exception, never the future default.

## 2026-10-27 研究消费与写作组件局部修订 / Bounded research and writing amendment

执行 [workflows/blog-research-writing-contract.md](workflows/blog-research-writing-contract.md)。新任务与涉及研究／风格变化的修订，先将当前可取得的真实用户请求及版本绑定到原 state／revision 依赖对象，再由既有 Plan 编译 `research_request`、`research_obligations` 与 `writing_contract`。主题 adopted 不豁免来源；无额外来源必须核对真实请求，不能从缺字段推断。无样稿的明确文字风格目标合法，但不能豁免另行批准的参考研究。共享门禁只验证文件、范围、版本与消费接线，宿主授权真实性、最新请求完整性、来源真实性及语义效果仍需各自真实证据。

Apply the linked bounded contract. For new tasks and revisions affecting research/style, bind the available actual user request/version into the existing state/revision dependencies; the existing Plan compiles `research_request`, `research_obligations` and `writing_contract`. Adoption never waives sources. Reconcile an empty additional-source inventory against the actual request, not absent fields. An explicit text-only style target is valid and does not waive separately approved reference research. The shared gate checks file/scope/version/application bindings; host authorization, latest-request completeness, source authenticity and semantic effects require their own actual evidence.

采用组件的目标章节、逐项 acceptance 与保留项由原独立 Audit 裁决；主质量回执及已有宿主完成事件同时绑定 application hash。正常新任务、adopted／resume、修订与 final 都复用同一实现；新增合同的综合 final 入口须回读当前 writer state。仅同步实际修改的 canonical Skill；本轮未修改 Skill，故镜像只读核对。原 20 分、FAQ／CTA、原创性、读者选择及理解审核保持有效。

The existing independent Audit adjudicates target sections, each acceptance criterion and preservation items. The main quality review and existing host completion event both bind the application hash. New/adopted/resumed/revision/final routes share one implementation; the comprehensive final entry rereads the current writer state for new contracts. Sync only changed canonical Skills; this slice changes none, so mirrors receive read-only checks. Preserve the existing 20 points, FAQ/CTA, originality, reader choice and comprehension gates.
