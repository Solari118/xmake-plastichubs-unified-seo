# 主链 v8 / Main chain v8

Use `scripts/route_task.py --state <state> --run-dir <run> --persist` and [the contract](../docs/market-to-content.md). None starts Market Data; unresolved topics start opportunity validation; adopted input still resolves CTA; existing articles enter Audit.

# Artifact-Aware Route Policy

## First Principle

Route from the latest artifact that can be verified, not from the workspace name and not automatically from Plan.

## Entry Rules

1. A topic, keyword, or blank-page article request starts at Plan.
2. A complete accepted Plan brief starts at Info.
3. A supplied article starts at Audit, even when it arrived through the Info or B2B legacy entry.
4. A Green audited article starts at B2B Image when visuals are missing, WordPress Image Metadata when approved visuals lack a passing metadata manifest, or Final Output when both approved visuals and metadata already exist.
5. A standalone image or retouch request runs B2B Image only.
6. Explicit phase-only requests stop after the requested phase unless the user asks for downstream completion.
7. A published article with dated GSC/GA4 evidence starts at Performance Review. A review request without usable data stops at `WAITING_FOR_PERFORMANCE_DATA`.

## Audit Rollback Decision

Audit examines the supplied article before requesting upstream work.

- Return to Info when the strategy can remain: technical explanation, prose, redundancy, missing decision rule, comparison execution, tone, metadata, CTA, link placement, or paragraph quality.
- Return to Plan when the article's intent, keyword, audience, primary service, outline logic, evidence requirements, comparison dimensions, brand scope, commercial mode, or SERP differentiation is materially wrong or missing.
- Ask the user only when the missing choice changes brand, legal/regulated scope, a material topic/intent change, an unresolved proprietary fact, or the requested deliverable. Keyword examples are direction hints; automatically match and audit the best eligible terms, preserving scoped topic/CTA approvals.

Exception for new Blogs: `blog-reader-orientation.md` requires one independent user choice between `偏向科普文` and `偏向无专业知识的大众` before Info writing or rewriting, even when Funnel and intent are known. Reuse a valid same-run choice on resume; do not repeat the question.

After rollback, replay all affected stages. A Plan repair requires Info and Audit again; an Info repair requires Audit again. Image and Final Output always consume the last Green audited article.

## Plan Evidence Order

After keyword approval, Plan must run in this order:

1. capture Google Top-10 relevant organic editorial/blog results;
2. if Google requires visible verification, provide the exact query link for the user to open in the in-app browser and stop at `WAITING_FOR_USER_BROWSER_VERIFICATION`; if tool or sandbox permission blocks access, state the exact permission and stop at `WAITING_FOR_TOOL_PERMISSION`;
3. resume the same query after user verification, or use `Best-effort` only after recording explicit downgrade approval;
4. complete the per-page intent, audience, format, structure, style, pacing, evidence, commercial, strength, gap, and ranking-hypothesis record;
5. calculate dominant intent, audience, and content format from all ten records;
6. evaluate site authority context, indexation/canonical risk, keyword difficulty evidence, CTR context, site content history/cannibalization, and competing-page strength; then run `query-page-ownership` and `internal-link-graph` against rendered/canonical state;
7. select one or more structure/style references from the Top-10;
8. choose the article archetype and compare the selected intent/format with the dominant route;
9. if either differs, present the alternative-angle tradeoff and stop at `WAITING_FOR_INTENT_APPROVAL` until the user explicitly approves;
10. produce the structure-adaptation map, style profile, module selection, differentiation, accepted owner/supporting relationship, current/desired graph references, and exact verified link deployment;
11. run the deterministic Plan gate and enter Info only on `PASS`.

Top-10 research without a selected executable structure/style reference is incomplete.

## No Hidden Restart

Do not silently rebuild Plan for every article. Record the Audit finding that justified an upstream rollback and the artifact version that replaced the prior one.


## Writer v9 reference extension

新增运行必须执行 `../workflows/writer-v9.md`；保持 v8 全部上游与下游能力。新增两阶段 `b2b-reference-article-intelligence`、`b2b-reference-profile-auditor` 嵌入 Plan；独立投喂使用 corpus_ingest 支线。双SERP、实际入库/检索、COMPOSITE_REFERENCE、20分唯一终审、内容授权及版本依赖以 v9 合同为准。以下旧 Top10/单一控制参考措辞在 v9 中按该版本合同解释，不能阻止已批准稀疏分支或强制单源；旧可验证产物仍保留兼容。

New runs must use `../workflows/writer-v9.md`, preserving all v8 upstream/downstream capabilities. The two reference phases run within Plan; standalone ingestion uses corpus_ingest. The versioned contract governs dual SERP, actual persistence/retrieval, composite synthesis, the sole 20-point Audit, content approval and dependencies. Legacy Top10/single-controller wording remains compatible with old artifacts and is interpreted through v9 for new runs. Use `../scripts/route_task.py --writer-state <state> --run-dir <run> --persist` and retain both legacy and v9 final-release checks.
