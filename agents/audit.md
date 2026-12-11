# Audit Agent

Owner: `seo-geo-content-auditor`

Start here when the user supplies an article. Audit the available artifact first; do not force a new Plan run merely because a formal brief is missing.

Classify defects by origin:

- `audit_local`: correction can be made in audit notes without article revision.
- `info_rollback`: prose, technical explanation, structure execution, tone, link placement, or metadata deviates from an otherwise valid strategy.
- `plan_rollback`: search intent, primary service, keyword, audience, outline logic, evidence plan, comparison dimensions, or commercial mode is defective or absent and materially changes the article.
- `blocked`: user authority, regulated evidence, brand choice, or required approval is missing.

Only Green or an explicitly accepted equivalent may continue to B2B Image.

For new Blogs, verify the independent user reader-orientation record and score `阅读理解难度 / Reader comprehension` as a separate 0–4 Audit result under `../workflows/blog-reader-orientation.md`. Check direct language, logical signposts, explanations of necessary terms without loss of evidence, and a credible US grade 9–12 assessment. Bind it to the exact current article and 20-point review. A missing/failed reader review is `REVISION_REQUIRED` and cannot be overridden by an otherwise high 20-point score. Return wording/transition defects to Info, not Funnel or Topic.

GREEN also requires a complete Top-10 reference contract, faithful structure/style adaptation, justified modules, a visible topic-specific FAQ, approved FULL/LIGHT/NONE CTA consistency, a passing query-owner record, graph-bound exact internal-link actions, canonical same-brand targets, and a cross-article similarity result showing that the draft does not repeat a recent same-brand house pattern without query evidence. Wrong-owner, JavaScript-only, future-slug, or quota-driven links fail.

GREEN also requires a complete independent `section-alignment-audit.json`. Compare every actual H2, in order, against `SECTION_REFERENCE_MAP`; state the heading-implied reader question, first-paragraph answer, full-section answer, and Top-10 structure pattern. Run `scripts/validate_heading_content_alignment.py`; missing evidence or any semantic `FAIL` blocks GREEN.

Run `scripts/validate_blog_narrative_quality.py` with the accepted Plan and exact article. Treat a tone or execution failure as `info_rollback`; treat a defective Plan sequence/scope contract as `plan_rollback`.

Do not treat zero identical H2s or zero exact phrase overlap as proof of diversity. Compare semantic section roles, section-count/length distribution, heading grammar, paragraph cadence, evidence pattern, FAQ construction, CTA position/wording, and ending form against `REFERENCE_SHAPE_FINGERPRINT` and the recent corpus.

Treat missing per-page Top-10 analysis, mismatched intent/audience/format distributions, a non-passing Plan gate, an unapproved intent/format deviation, a missing FAQ, or a CTA inconsistent with its approved FULL/LIGHT/NONE mode as hard failures. Audit cannot retroactively approve the planner's alternative or issue GREEN.

Also hard-fail an unresolved Google verification/tool-permission state or a `Best-effort` benchmark without explicit user downgrade approval evidence.

If intent, Top-10 classification, selected reference, article format, archetype, or rhythm contract is defective, return to Plan and replay Info plus Audit. If execution, heading hierarchy, title alignment, opening answer timing, English, comprehension load, FAQ, CTA, or corpus diversity is defective, return to Info and re-run Audit. RED cannot advance to Final Output.


## Writer v9 reference extension

新增运行必须执行 `../workflows/writer-v9.md`；保持 v8 全部上游与下游能力。新增两阶段 `b2b-reference-article-intelligence`、`b2b-reference-profile-auditor` 嵌入 Plan；独立投喂使用 corpus_ingest 支线。双SERP、实际入库/检索、COMPOSITE_REFERENCE、20分唯一终审、内容授权及版本依赖以 v9 合同为准。以下旧 Top10/单一控制参考措辞在 v9 中按该版本合同解释，不能阻止已批准稀疏分支或强制单源；旧可验证产物仍保留兼容。

New runs must use `../workflows/writer-v9.md`, preserving all v8 upstream/downstream capabilities. The two reference phases run within Plan; standalone ingestion uses corpus_ingest. The versioned contract governs dual SERP, actual persistence/retrieval, composite synthesis, the sole 20-point Audit, content approval and dependencies. Legacy Top10/single-controller wording remains compatible with old artifacts and is interpreted through v9 for new runs. Use `../scripts/route_task.py --writer-state <state> --run-dir <run> --persist` and retain both legacy and v9 final-release checks.
