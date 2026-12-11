# Handoff Contract

Every run uses `run_id` and versioned artifacts. Paths below are logical; implementations may use Markdown, JSON, or both when schema fields remain equivalent.

| From | To | Required payload | Explicitly excluded |
|---|---|---|---|
| Orchestrator | Plan | task envelope, approved user constraints, brand evidence pointers | unrelated conversation, downstream scratch |
| Plan | Info | accepted machine-readable Plan brief, passing Plan-gate record, complete Top-10 classifications, resolved SERP access/browser-verification state, explicit approval evidence for any `Best-effort` downgrade, intent/audience/format distributions, dominant and selected routes, accepted query-owner/supporting record, current/desired graph references, exact contextual link actions, selected structure/style records, `SECTION_REFERENCE_MAP`, article archetype, adaptation map, public/private flags | planner chain-of-thought, raw browser session state, copied competitor prose, unverified future slugs, unresolved owner conflict, unresolved verification or permission block, unapproved `Best-effort` downgrade, unapproved alternative intent/format |
| Info | Audit | Plan brief, article version, writer self-check, reference-adaptation record, `HEADING_CHANGE_RECORD`, internal-link manifest, recent-article comparison set, private claim ledger | discarded prose, unrelated drafts |
| Audit | Plan | plan-origin findings, affected fields, evidence gap, required replay | full Audit scratch, image ideas |
| Audit | Info | scoped findings, passages, acceptance criteria, preserved elements | unrelated Plan redesign |
| Audit | B2B Image | Green article, passing `section-alignment-audit.json`, visual brief with at least three distinct section-level visual jobs, brand/text constraints | competitor URLs, private source ledger, audit deliberation |
| B2B Image | WordPress Image Metadata | at least three approved standalone asset files per article, prompts record, placement map, visible subject/action, technical context, purpose, decorative status, and final filename | failed attempt payloads, competitor references, unrelated private evidence |
| WordPress Image Metadata | Final Output | passing `image-metadata-manifest.json`, per-image filename, media-default alt, page-instance alt, title, caption policy, description, WordPress payload, and live verification receipt when applicable | unverified filename inference, private source paths, failed upload credentials or payloads |
| Audit + Image + Metadata | Final Output | Green article, passing `section-alignment-audit.json`, approved images, passing image metadata manifest, verified internal-link manifest, accepted query-owner record, graph/action references, output mode | non-public evidence and legacy snapshots |
| Final Output | Performance Review | published URL, publication date, archetype/reference metadata, final link manifest, rendered-link release receipt, graph change-log reference, 30/60/90 schedule | private SERP scratch and unrelated article drafts |
| Performance Review | Plan | intent, competition, cannibalization, CTR, indexation, or archetype findings requiring strategy change | raw analytics exports not needed for planning |
| Performance Review | Info | passages/modules needing title, introduction, structure, answer, CTA, or internal-link revision | unrelated analytics and strategy redesign |

For new Blogs, the Plan → Info handoff passes through the independent `reader-orientation` gate in `blog-reader-orientation.md`. Add the same-run user choice record to the handoff; do not infer it from `AUDIENCE`, Funnel, or search intent. Info → Audit also carries the choice, and Audit → Image/Final Output carries the separately bound 0–4 reader-comprehension review alongside the existing 20-point result. A supplied article may start at Audit, but any subsequent Info rewrite must pass the choice gate.

## Version Rule

Accepted artifacts are immutable. Use names such as `plan.v2`, `article.v3`, and `audit.v3`. Every successor records `supersedes`, `created_by_stage`, `reason`, and `input_versions`.

## Contract Mismatch

A missing optional field does not force an upstream restart. A missing field triggers rollback only when Audit shows that it materially changes intent, technical accuracy, evidence safety, brand scope, or final acceptance.

`PLAN_GATE_STATUS=PASS` is mandatory, not optional. `WAITING_FOR_INTENT_APPROVAL`, `WAITING_FOR_USER_BROWSER_VERIFICATION`, and `WAITING_FOR_TOOL_PERMISSION` are not accepted Plan briefs and cannot be handed to Info.

## Upstream v8 / 上游交接

Use `schemas/opportunity-state.schema.json` and `docs/market-to-content.md`. Pass only approved state references, scores, actions and CTA; never raw conversation. `CONTRACT_VERSION: 8`, `CTA_MODE: FULL | LIGHT | NONE`, `CTA_APPROVAL:` and `OPPORTUNITY_HANDOFF:` extend Plan.


## Writer v9 reference extension

新增运行必须执行 `../workflows/writer-v9.md`；保持 v8 全部上游与下游能力。新增两阶段 `b2b-reference-article-intelligence`、`b2b-reference-profile-auditor` 嵌入 Plan；独立投喂使用 corpus_ingest 支线。双SERP、实际入库/检索、COMPOSITE_REFERENCE、20分唯一终审、内容授权及版本依赖以 v9 合同为准。以下旧 Top10/单一控制参考措辞在 v9 中按该版本合同解释，不能阻止已批准稀疏分支或强制单源；旧可验证产物仍保留兼容。

New runs must use `../workflows/writer-v9.md`, preserving all v8 upstream/downstream capabilities. The two reference phases run within Plan; standalone ingestion uses corpus_ingest. The versioned contract governs dual SERP, actual persistence/retrieval, composite synthesis, the sole 20-point Audit, content approval and dependencies. Legacy Top10/single-controller wording remains compatible with old artifacts and is interpreted through v9 for new runs. Use `../scripts/route_task.py --writer-state <state> --run-dir <run> --persist` and retain both legacy and v9 final-release checks.

## Group Marketing Amendment / 集团营销契约修订

New Plan bundles require `marketing_policy_binding` from `reference_engine.marketing.policy_binding()`. New ArticleQualityReview uses `config/writer-quality-rubric.json.version` and `marketing_review`: `policy_binding`, `article_hash`, `relationship_decision`, `relationship_reason`, `revision_kind`, grounded `claims`, `capability_changes`; existing-article reviews also bind `baseline_text`, `baseline_hash`, complete `baseline_capabilities` and independent `baseline_inventory_review`. Capability reductions require current user approval of the exact change; unrelated claims may be classified OUT_OF_SCOPE with reason. Awarded content points require current article quotes. Display content_total/19, delivery_readiness/1 and total/20; missing workflow authorization is a separate gate.

新 Plan 和审核消费同一政策／能力表 hash；旧评分仅作历史记录。现有文章需原文基线、完整卖点清单及独立保留审核；不能悄悄删减能力数字。每个正文得分项要有当前原句，正文19项和交付1项分别显示；授权缺项单独作为门禁，不多处重复扣分。优先自动完成已授权工作，局部PASS不等于全文审核。

现有文章修订范围、参考宿主完成记录及外部改写证据字段统一见 [execution-integrity.md](execution-integrity.md)。

Use the execution-integrity contract for existing-revision scope, reference host completion and external-rule rewrite evidence.
