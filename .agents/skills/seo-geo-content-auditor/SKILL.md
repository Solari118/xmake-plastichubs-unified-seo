---
name: seo-geo-content-auditor
description: Audit XMAKE or PlasticHubs articles against a Plan brief, live Google Top-10 benchmark, selected structure/style references, article archetype, adaptation map, recent same-brand corpus, evidence, and verified internal links. Use for final quality verdicts, reference-adaptation checks, cross-article similarity checks, revision actions, red/yellow/green status, or pre-publication audits. Do not create upstream strategy or draft a new article from scratch.
---

# SEO/GEO Content Auditor

## Owned Job

Decide whether a draft is ready, needs targeted revision, or requires substantial rework. Audit against the Plan brief and source evidence rather than a generic article template.

For new Blogs, apply `../../workflows/blog-reader-orientation.md`: verify the independent user choice and produce a separately bound `阅读理解难度 / Reader comprehension` 0–4 review. Do not merge it into or replace the existing 20-point rubric; missing/failed comprehension prevents GREEN.

Review the current output of `../../scripts/check_blog_readability.py` and its limitations. Judge actual sentences, transitions and terms independently; if Flesch–Kincaid and SMOG disagree, record both and explain the assessment instead of choosing one silently.

At activation, report `Route: Audit > seo-geo-content-auditor`, the audit/revision stage, and requested deliverable mode in one concise bilingual line.

## Workflow

1. Read [Content Brief Contract](references/content-brief-contract.md), [Audit Rubric](references/audit-rubric.md), [SERP Benchmark Review Rules](references/serp-benchmark-review-rules.md), and the supplied brief.
2. Identify public brand, content type, `PRIMARY_SERVICE`, primary intent, primary keyword, `CROSS_SERVICE_LINK_PLAN`, and `COMMERCIAL_BRIDGE_MODE`.
3. Validate the Top-10 environment, SERP access state, browser-verification state, explicit approval evidence for any `Best-effort` downgrade, all required fields in each result, intent/audience/format distributions, selected route, `PLAN_GATE_STATUS=PASS`, selected references, archetype, adaptation map, style profile, reference shape fingerprint, article rhythm route, module list, site/competition context, query-owner record, current/desired graph receipt, exact internal-link actions, differentiation, and originality guardrails.
4. Compare the draft against all ten results and the selected reference set for intent fit, structure/style execution, essential coverage, gap closure, information gain, and derivative-copy risk.
5. Test every `INTENT_COMPLETION_CRITERIA` item and locate the early core answer.
6. Compare the article with `STRUCTURE_ADAPTATION_MAP`, `SECTION_REFERENCE_MAP`, `STYLE_PROFILE`, `MANDATORY_MODULES`, `MODULES_TO_OMIT`, and `SECTION_ROLE_MAP`. For every actual H2, separately record the reader question implied by the heading, the first-paragraph answer, the full-section answer, and the selected Top-10 structure pattern. Do not accept an abstract role label as evidence.
7. Run the cross-article similarity check against the declared recent same-brand comparison set. Compare H1/H2/H3 hierarchy, title alignment, opening answer timing, semantic section roles and narrative order, H2 count, section-length distribution, heading grammar, paragraph cadence, evidence/list/table form and placement, comprehension load, English naturalness, AI-pattern signals, FAQ position/question pattern, CTA position/wording, ending form, and media logic. Exact-heading or n-gram differences alone do not pass this gate.
8. Create `section-alignment-audit.json` as the independent Audit-stage evidence, then run `scripts/validate_heading_content_alignment.py <article.md> <section-alignment-audit.json>`, `scripts/validate_blog_conversion_modules.py`, `scripts/validate_blog_narrative_quality.py <plan.json> <article.md>`, and `scripts/validate_blog_corpus_similarity.py`. The H2 audit must cover every H2 in order and quote evidence that exists in the first paragraph and section body. Any missing record, evidence mismatch, semantic `FAIL`, forbidden tone hit, unapproved FAQ interruption, or H2 scope failure is a hard failure; a narrative checklist or aggregate score cannot override it.
9. When a WeChat reference pack exists, audit its query portfolio first: correct brand scope, service coverage, Semrush/Google provenance, technical-dimension diversity, and noise exclusions. Then compare the draft with selected source functions and available private excerpts. Fail for a single-literal-query search without justified scope, close translation, paragraph-by-paragraph paraphrase, distinctive-outline copying, copied cases/tables/images, or unverified WeChat technical claims.
10. Check task-specific readability, minimum length, and artifact-delivery requirements when supplied.
11. Check `REVISION_SCOPE` and `SOURCE_ELEMENTS_TO_PRESERVE`; require the smallest correction scope that resolves the defect.
12. Run hard gates before assigning points.
13. Score all eight rubric dimensions with evidence from the draft, selected reference contract, recent corpus, and benchmark.
14. List findings first, ordered `Blocker`, `High`, `Medium`, then `Low`.
15. Quote the smallest exact passage needed to identify each problem and provide a specific correction.
16. Preserve good sections. Produce a replacement outline only for Red status or when structure is the main Yellow-status defect.
17. Use [Audit Report Template](templates/audit-report-template.md) for the final bilingual report.

### Whole-article promise and reference application / 全文承诺与写法应用

- Before approving `approved_intent`, state the exact reader decision promised by the current H1 and accepted Plan. Check the first direct answer at the timing the Plan approved. Then walk the actual H2s in order and check the conclusion or final decision paragraph. Record what each section adds to that same decision. For reference-led writing, separately trace the adopted structure, sentence, rhythm, or style technique from its source span to its planned adaptation and current article span. Record a justified exclusion or retention as such. Describe an actual rewrite only when before/after text is available.
- If the opening defines a term or explains one quote while the title promises a project decision, test whether the rest of the article completes the promised decision and whether the answer appears at the approved time. If the article fails the approved intent, mark existing `approved_intent=FAIL` even if all H2s pass individually. Route a brief or promise defect to Plan and an execution defect to Info. Check intent after a local edit against the affected opening, any table, and conclusion using the current article hash. Keep the existing 20-point and comprehension gates.
- 通过 `approved_intent` 前，写明本版 H1 与已接受 Plan 承诺读者做出的具体决定。在 Plan 批准的位置核对首次直接答案，再按实际 H2 顺序和结论逐项核对每节如何推进同一个判断。借鉴参考时，分别记录已采用的结构、句法、节奏或文风规则，由原文证据、Plan 重组到本版正文位置逐一对应。保留或排除写明理由，只有实际前后文存在才记为改写。
- 开篇只解释一个术语或一条报价，而标题承诺项目决策时，核对全文是否完成该决策、以及答案出现时机是否符合 Plan。批准意图未完成，沿用原 `approved_intent=FAIL`，即使每个 H2 各自通过也不放行。Plan 方向错误回 Plan，正文执行错误回 Info。局部编辑后按本版文档指纹回查受影响的开头、表格、结论，保留原 20 分和读者理解门槛。

## Hard Gates

Any hard-gate failure forces Red status regardless of numerical score:

- Use the owner-approved group relationship and capability policy in `policies/group-marketing-policy.md`; relevant XMAKE/RapidDirect mentions and group-supported capabilities are allowed. Preserve the publishing brand's service focus and conversion destination.
- A third-party brand name, third-party URL, competitor link, `Source:` label, or external-research attribution appears in public copy without explicit approval.
- Publishing ownership or group relationship is wrong or unclear; relevant authorized XMAKE/RapidDirect mentions are allowed.
- PlasticHubs is assigned an unsupported non-plastic direct service.
- A material claim, citation, standard, certification, metric, tolerance, guarantee, safety statement, or competitor fact is fabricated or materially wrong.
- A critical claim cannot be traced because required evidence is missing and publication would create material technical, legal, or commercial risk.
- The article contradicts the primary user intent or promotes a service unrelated to the topic.
- `SERP_RESEARCH_REQUIRED=Yes` but the Top-10 benchmark is missing, has fewer than ten analyzed editorial/blog records without transparent substitutions, is `Blocked`, materially incomplete, or falsely labeled `Validated`.
- Google verification or tool-permission access remains unresolved, `Best-effort` was used without explicit user downgrade approval and evidence, or either wait state was bypassed.
- The Top-10 pack is title-only, any page lacks the required intent/audience/format/structure/style analysis, declared distributions do not match the ten records, or `PLAN_GATE_STATUS` is not `PASS`.
- The selected primary intent or content format differs from the observed dominant route without explicit user approval evidence. General requests for originality or variety are not approval for a specific intent shift.
- Required structure/style references, archetype, adaptation map, style profile, or module selection are absent.
- `REFERENCE_SHAPE_FINGERPRINT` or `ARTICLE_RHYTHM_ROUTE` is absent, vague, or not visibly executed.
- The article materially ignores the selected reference contract and substitutes a habitual universal house outline.
- `SECTION_REFERENCE_MAP` is absent, vague, cites pages outside the Top-10 pack, or is not visibly executed.
- `section-alignment-audit.json` is missing, was produced as an Info self-check, does not cover every actual H2 in order, contains evidence not found in the article, or fails `validate_heading_content_alignment.py`.
- Any H2 promises a different question, scope, object, or decision from the answer in its first paragraph or full section.
- A core section appears after FAQ without the explicit Plan exception, named affected headings, placement rationale, and Top-10 support required by `FAQ_PLAN`.
- A narrow negative-comparison H2 governs three or more distinct H3 topics, or a multi-topic section lacks the planned `multi-topic-umbrella`/comparison scope contract.
- `validate_blog_narrative_quality.py` reports a forbidden tone term, FAQ-flow defect, or H2-scope defect.
- The article repeats a recent same-brand semantic section sequence or rhythm profile without query/reference justification, even when headings and exact phrases differ.
- A final Blog lacks a clearly labeled, topic-specific FAQ with at least three useful non-duplicate answers.
- A final Blog violates its approved FULL/LIGHT/NONE CTA mode. FULL requires the detailed action, selected-brand next step, useful inputs and same-brand URL; LIGHT follows its approved brief inline form; NONE omits the commercial CTA. Never fail an approved NONE solely because a CTA is absent. A generic `contact us` does not satisfy FULL.
- Independently read the CTA as a buyer would. A technically complete CTA still fails the reader-experience review when it becomes a company introduction, a pile of capabilities, or an unrelated group-brand promotion. Check whether its action follows naturally from the preceding section and offers a useful next step. Record the finding separately from the 20-point score; do not award GREEN merely because a URL, input list, and brand names are present.
- For a scoped edit, compare the current article with the accepted predecessor. Inventory removed secondary keywords, numerical capabilities, credentials, links, and buyer-useful claims. Record each as retained elsewhere, intentionally removed with applicable authorization, or unresolved. An approved CTA tone change does not authorize silent article-wide deletion of accepted capabilities. Re-audit the changed section and dependent SEO/brand/conversion checks on the new hash; broader structure changes require full Audit.
- The final article copies or closely paraphrases competitor language, distinctive headings, proprietary examples, unique tables, or one competitor's full outline.
- A final-labeled artifact ignores an explicit user minimum length, readability target, or required delivery format.

Ordinary XMAKE manufacturing, finishing, self-operated factory, owned-equipment, engineering, inspection, and supply-chain capability are project-approved defaults and are not hard failures solely because independent Chinese registry evidence is unavailable. Exact figures, certifications, legal qualifications, regulated work, guarantees, and safety-critical claims remain evidence-controlled.

## Scoring

Use the 20-point rubric in [Audit Rubric](references/audit-rubric.md).

- `GREEN`: 19-20, no hard fail, publishable after ordinary human approval.
- `YELLOW`: 15-18, no hard fail, targeted revision required.
- `RED`: 0-14 or any hard fail, substantial rework required.

Do not inflate scores. Explain every deduction. A reasonable qualifier is not a trust failure; false certainty is.

## Commercial Mode Review

- `none`: broker contrast should be absent; forced sales comparison is a defect.
- `soft`: expect limited contextual relevance, usually integrated into a technical or CTA section.
- `explicit`: expect a clear, factual sourcing-model comparison tied to buyer criteria.

Do not require or reward invented markup percentages, savings percentages, universal speed claims, or competitor attacks.

## SEO/GEO Review

- Evaluate topic clarity, query coverage, entity coverage, intent satisfaction, owner/supporting-page separation, canonical target validity, anchor/context fit, and rendered-link readiness. Wrong-owner, non-canonical, JavaScript-only, or quota-driven links fail.
- Do not require the exact keyword in a fixed set of positions.
- Check direct answers, conditions, limitations, internally sourceable facts, private evidence traceability, information gain, and useful subquestion coverage.
- Keep external sources and competitor URLs in the private brief, SERP pack, audit evidence, or claim ledger marked `Internal — Not for Publication`. Do not reward public third-party links or attribution.
- Require public links to default to the selected brand's own domain. Any exceptional outbound link needs explicit approval and commercial/SEO review; paid placements must be qualified with `rel="sponsored"` or `rel="nofollow"`.
- Check that metadata and structured-data recommendations match visible content.
- Do not require special AI files or promise generative-engine citations.
- Compare against the complete Top-10 benchmark. Verify that the approved primary or multi-reference adaptation is visible, the remaining results were used for validation and gap detection, and the draft is neither a stitched summary nor a derivative copy.
- Treat ranking explanations only as hypotheses and reject unsupported causal claims.

## Reference Adaptation, Corpus Diversity, And Tone Review

- Check whether the opening mode, pacing, evidence density, transitions, tone, and ending execute `STYLE_PROFILE`. Do not impose SPEAR, definition-first, or answer-first forms when Plan selected another mode.
- For comparison content, map every core H2 to shared buyer criteria and confirm both options remain visible. A long one-sided section is acceptable only when it states how that detail changes the comparison.
- Require FAQ and approved FULL/LIGHT/NONE consistency for every Blog. Check answer-first blocks, tables, RFQs, DFM, failure modes, and conclusions only when selected by the brief.
- Reject mechanical cadence or fragmented logic, but do not require identical paragraph length.
- Reject fewer than three FAQ questions, duplicate FAQ answers, questions already answered verbatim in the body, generic topic-free FAQ headings, and cross-article reuse of the same question set without query evidence.
- Require a visible topic-specific CTA heading or callout, a concrete selected-brand action, useful inputs or next step, reader value, and direct same-brand URL. CTA position and wording must follow the brief and differ from recent sibling articles when intent allows.
- Check every H2 for a distinct reader job. A decision matrix and later “when to choose” sections should be consolidated when they repeat the same criteria.
- Treat slogans and compressed metaphors as failed headings when a reader cannot predict the section's subject and decision. Route an execution-level heading/body mismatch to Info; route a defective Top-10-derived section map to Plan.
- Compare the recent corpus for repeated opening, H2 order, evidence modules, CTA placement, and image logic. Unjustified high similarity prevents GREEN and returns the defect to Plan or Info.
- Specifically test for the recurring `explanation → cautions → supplier inputs` sequence, similar H2 counts, uniform section lengths, and near-identical CTA endings. Treat these as structural similarity even when labels differ.
- Confirm that the engineering-control guide remains available but appears only when explicitly selected by Plan; do not penalize it merely for being an older approved archetype.
- Route upstream defects deterministically: wrong intent, reference selection, format, archetype, or rhythm contract returns to Plan; weak execution, hierarchy, English, complexity, FAQ, CTA, or corpus diversity returns to Info. After repair, replay every affected downstream stage and re-run Audit. No RED article may enter Final Output.
- Confirm that selected reference functions were adapted without copying distinctive expression, proprietary examples, unique tables, or a near-duplicate outline.
- Replace generic `Quick Answer`, `Fast Guide`, or `Rapid Decision` headings when they add no task meaning; do not penalize a factual discussion of speed.
- When `READABILITY_TARGET` exists, evaluate it and check that technical terms are defined before use. For every Blog, independently remeasure the actual English body before GREEN or human review. At or below 2,000 body words, or below a higher explicit minimum, return a T0 failure to Info. Headings, tables, FAQs, references, CTAs and link URLs are excluded. / 每篇 Blog 的独审须以当前英文正文重新计词。2,000 词及以下或未达到显式更高要求，属于 T0 失败，退回 Info。
- Run a literal Tone Check for: `delve`, `embark`, `craft`, `crafting`, `unlock`, `discover`, `utilize`, `utilizing`, `dive deep`, `unveil`, `harness`, `elucidate`, `enlightening`, `esteemed`, `game-changer`, `skyrocket`, `revolutionize`, `disruptive`, `groundbreaking`, `cutting-edge`, `remarkable`, `powerful`, `world-class`, `real-world`, `shed light`, `imagine`, `realm`, `abyss`, `tapestry`, `illuminate`, `glimpse into`, `navigating`, `landscape`, `stark`, `testament`, `bustling`, `opened up`, `ever-evolving`, `you're not alone`, `in a world where`, `it remains to be seen`, `pivotal`, `intricate`, `hence`, `furthermore`, `however`, `moreover`, `in summary`, `in conclusion`, and `in closing`.
- Use the owner-approved group relationship and capability policy in `policies/group-marketing-policy.md`; relevant XMAKE/RapidDirect mentions and group-supported capabilities are allowed. Preserve the publishing brand's service focus and conversion destination.

## Output Boundary

- Audit and prescribe; do not silently replace the entire article.
- If a section is sound, write `No change needed.`
- Proposed text must not introduce new unsupported claims.
- Proposed public text may include relevant authorized group names/links. Resolve other attribution needs separately; preserve existing approved capability claims and disclose any proposed capability reduction.
- Output Chinese first, English second.
- For paginated preview or Word delivery, verify the artifact rather than only the chat text. Render and inspect pages when supported; otherwise state that only structural QA was completed.
- Persist approved corrections to the artifact and do not claim Word-ready status when font, punctuation, tables, links, or page breaks were not visually checked.
- Do not recommend a full rewrite when local or sectional repair can restore intent, accuracy, comparison logic, tone, or readability. Record why any scope expansion is necessary.


## Writer v9 reference extension

新增运行必须执行 `../../workflows/writer-v9.md`；保持 v8 全部上游与下游能力。新增两阶段 `b2b-reference-article-intelligence`、`b2b-reference-profile-auditor` 嵌入 Plan；独立投喂使用 corpus_ingest 支线。双SERP、实际入库/检索、COMPOSITE_REFERENCE、20分唯一终审、内容授权及版本依赖以 v9 合同为准。以下旧 Top10/单一控制参考措辞在 v9 中按该版本合同解释，不能阻止已批准稀疏分支或强制单源；旧可验证产物仍保留兼容。

New runs must use `../../workflows/writer-v9.md`, preserving all v8 upstream/downstream capabilities. The two reference phases run within Plan; standalone ingestion uses corpus_ingest. The versioned contract governs dual SERP, actual persistence/retrieval, composite synthesis, the sole 20-point Audit, content approval and dependencies. Legacy Top10/single-controller wording remains compatible with old artifacts and is interpreted through v9 for new runs. Use `../../scripts/route_task.py --writer-state <state> --run-dir <run> --persist` and retain both legacy and v9 final-release checks.

## 统一集团营销政策 / Shared Group Marketing Policy

执行 `../../policies/group-marketing-policy.md` 和 `../../config/group-marketing-policy.json`；不再采用公开品牌隔离或逐篇原始证明门禁。保留当前页面归属、技术卖点、已批准集团能力与资质的直接继承及转化入口；不得另设持有人核对门槛。

Apply the shared group policy and capability register. Public brand isolation and per-article raw-proof requirements are retired; preserve page ownership, approved technical selling points, direct inheritance of approved group capabilities and credentials, and conversion paths without a separate holder check.

现有文章参考辅助修订按 `../../workflows/execution-integrity.md` 的批准范围分支运行，先范围诊断、参考独立审核与冻结，再对比修订、重新终审和交付；不伪造新的 Google Top-10 或重复索要既有主题授权。策略变化仍回上游审核。镜像入口的相对项目路径按 canonical root 解析。

Reference-assisted existing-article revisions use the scoped branch in the execution contract: diagnose scope, freeze independently reviewed references, compare/revise, re-audit and deliver. Do not fabricate new Google Top-10 results or repeat existing topic approval. Strategy changes still return upstream. Resolve project-relative paths from mirror entry points against the canonical root.
