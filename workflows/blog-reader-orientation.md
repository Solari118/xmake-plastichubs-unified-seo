# Blog reader orientation and comprehension / Blog 读者偏向与理解难度

Effective for new Blog writing runs from 2026-09-28 (Asia/Shanghai). This amendment is additive to the approved Funnel, Topic, CTA, Plan, 20-point Audit, and release contracts. It does not change search intent, funnel stage, selected SERP audience, or the publishing brand.

## T0 decision before Info / 写作前的 T0 人工选择

Ask the user once for each new Blog run, before writing or rewriting: “这篇文章的读者偏向请选择：①偏向科普文（工程师等有专业背景的读者）；②偏向无专业知识的大众（保留专业知识和可靠资料，用更容易理解的语言解释）？ / Which reader orientation do you want for this Blog: (1) technical popularization for engineers, or (2) clear explanations for people without specialist knowledge, while keeping the technical facts and evidence?” Do not choose from SERP intent, Funnel, keyword, user sophistication, or a previous article. An explicit choice already given for the same run is inherited; do not ask again on resume. A changed run/topic or an explicit change of choice requires a new record.

Record `reader_orientation` in the writer run state using the existing approval format: `actor=user`, `decision=approved`, and `scope` exactly `偏向科普文` or `偏向无专业知识的大众`; include `kind=reader_orientation`, matching `brand` and `run_id`, `subject_hash=sha256(canonical({brand,run_id}))`, the user's actual `user_statement`, a traceable `source_ref`, `approval_id`, and an aware ISO-8601 `timestamp`. The host owns authenticity; JSON fields and hashes are traceability checks, not proof of human identity. Missing or invalid choice stops at `WAITING_FOR_READER_ORIENTATION`. It is independent of `WAITING_FOR_INTENT_APPROVAL`, Funnel/Topic approval, and CTA approval.

Existing frozen pre-amendment articles may remain on their historical route. Any new Info drafting or rewriting after the amendment must obtain the choice, including when reusing an older Plan. A supplied article can enter Audit first; if Audit returns it to Info, obtain the choice before rewriting.

On an Audit-to-Info rollback with a predecessor article still present, set `info_rewrite_requested=true` in the writer state. The Router then checks the reader choice and returns an Info-ready action for a versioned successor; it does not mistake the old `article` path for the new draft.

## Shared English target and two modes / 英文目标与两种表达方式

All English Blogs target US grades 9–12. This is an editorial reading level, not permission to dilute facts or a guarantee from one formula. Keep technical terms and sourceable evidence when they matter; explain them at first use and connect each term to a part, condition, consequence, or decision. Readability formulas are diagnostic and may misread acronyms or technical terms; record method and limitations, then judge actual passages.

Run the offline `scripts/check_blog_readability.py <article.md>` diagnostic on the current English draft. It reports Flesch–Kincaid and SMOG separately on prose-only text. If the methods disagree, show both and resolve the difference in the independent Audit with passage-level evidence; never select a favorable number silently or pad sentences to game a formula.

- `偏向科普文`: retain the existing engineer-facing technical depth and peer-to-peer voice. Use precise terms and mechanisms, but avoid academic phrasing and unexplained transitions.
- `偏向无专业知识的大众`: keep the same evidence and necessary technical content. Lead with the everyday meaning, use a concrete part or situation, explain terms briefly, and make paragraph-to-paragraph logic visible. Add H3 signposts only where the reader job changes; do not force a universal heading template or patronizing voice.

The Chinese review draft is Chinese-first for human review and should be clear in its own language, not a literal English translation. The final English publication draft must be natural English. Both layers must preserve the same technical conditions and limitations.

## Separate Audit score / 独立审核评分

Keep the approved ArticleQualityReview at **20 points**. Add a separately reported `阅读理解难度 / Reader comprehension` score of **0–4**, never relabeling the total as 24/24 or silently changing old thresholds. The independent Audit records four 0/1 criteria with article-grounded quotations and reasons: (1) direct language, (2) clear logic and signposts, (3) necessary technical terms explained without losing evidence, (4) credible US grade 9–12 assessment with method and limitations. The independent review must bind the exact article hash, the reader-choice record, and the current ArticleQualityReview hash. Report `20-point score` and `reader-comprehension score` side by side.

For new runs, all four reader criteria must pass before GREEN, content approval, images, or final release. A weak or unverified grade assessment is `REVISION_REQUIRED`, not an invented PASS. A formula alone cannot overrule an informed human reading check; conversely, a confident claim without method/evidence does not pass. If the article is still a review draft, report a writer self-check as provisional and do not borrow an earlier article's Audit score.

Owner: Manufacturing Content Pipeline. Review cadence: on each real Blog run and when the rubric changes. `input_files`: Plan bundle, writer run state, exact English article, Chinese review draft when requested, ArticleQualityReview and its independent completion evidence. `output contract`: user-choice record, two aligned drafts when review mode applies, separate 0–4 Audit record and truthful route status. `rollback boundary`: preserve accepted Plan/topic/funnel/CTA and v1 articles; create versioned successors for changed text or reader-choice decisions. No existing approval is silently invalidated by unrelated prose edits.
