# 产物契约 / Artifact contract

所有字段是本次运行的本地数据，不提交到公开包。All fields describe local run data and must not be committed into this public package.

| 阶段 / Stage | 必需产物 / Required artifact | 通过条件 / Pass condition |
| --- | --- | --- |
| Market | `market-evidence.json` | 日期、来源、可用性、缺口明确 / dates, sources, availability, gaps |
| Funnel | `funnel-decision.json` | 页面类型与用户批准 / page type and user approval |
| Topic | `topic-opportunity.json`, `topic-audit.json` | 精确词数据回执、独立审核与同一候选批准 / exact-query evidence, independent review and approval of the same candidate |
| CTA | `cta-decision.json` | `FULL/LIGHT/NONE` 与用户批准 / mode and user approval |
| Plan | `plan-brief.json`, `reference-review.json` | 双 SERP、参考审查、研究义务、写作约定、页面归属、内链、适配及 Plan gate / dual SERP, reference review, research obligations, writing contract, page owner, links, adaptation and Plan gate |
| Reader | `reader-orientation.json` | 本次明确选择 / same-run explicit choice |
| Info | `article.vN.md`, `writer-self-check.json` | 原创正文、FAQ、CTA 模式、证据与参考适配 / original copy, FAQ, CTA mode, evidence and adaptation |
| Audit | `audit.vN.json` | 独立 20 分、独立理解 0–4 分、问题及 verdict / independent 20-point and 0–4 scores, issues, verdict |
| Approval | `content-approval.json` | 用户批准与当前正文 SHA-256 绑定 / user approval bound to current article SHA-256 |
| Assets | `images/`, `image-metadata.json` | 逐张独立图和字段 / each image and its fields |
| Final | `package.zip`, `release-receipt.json`, review preview / 审核预览 | 五份 Word 和逐张图片、逐页检查、FAQ 渲染、SHA-256 与可开链接 / five Word documents and separate images, page-by-page checks, FAQ rendering, SHA-256 and a working preview link |

任何 `WAITING_*`、`REVISION_REQUIRED` 或 `BLOCKED` 均不是完成。Any `WAITING_*`, `REVISION_REQUIRED`, or `BLOCKED` state is not completion.

保存批准者、批准时间、被批准文件的 SHA-256 和依赖版本。Do not infer approval from a general request; save who approved what, when, the approved file SHA-256, and dependency versions.

对外发布的分析必须标记哪些是事实、假设与推断。Label facts, assumptions, and inferences in outward-facing analysis.
