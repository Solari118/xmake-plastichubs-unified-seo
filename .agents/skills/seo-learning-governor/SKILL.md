---
name: seo-learning-governor
description: Compare completed SEO actions with 30/60/90-day GSC, GA4, ranking, CTR, and conversion evidence and propose governed workflow improvements without self-modifying agents or skills.
---

# SEO Learning Governor

Use this skill after performance-review evidence exists.

## Workflow

1. Trigger on completed-action-linked 30/60/90-day evidence, a scheduled monthly algorithm review, or a repeated verified false-positive/route failure.
2. Match completed action IDs to observations and separate correlation from causation.
3. Compare outcomes by content form, search intent, source confidence, implementation type, and sample size.
4. Produce `KEEP`, `TEST`, `REVISE`, or `RETIRE` proposals.
5. For any Agent, Skill, threshold, or routing change, create a proposal matching `extensions/agentic-seo/schemas/learning-change-proposal.schema.json`.
6. Include the exact target file, current hash, before/after summary, proposed patch, evidence, regression tests, risk, and rollback point.
7. Stop at `WAITING_FOR_GOVERNANCE_APPROVAL`. Apply nothing until the user explicitly approves that proposal.

Observation logging may be automatic. Prompts, Agents, Skills, routes, thresholds, and live content must never be modified automatically.

## 统一集团营销政策 / Shared Group Marketing Policy

执行 `../../policies/group-marketing-policy.md` 和 `../../config/group-marketing-policy.json`；不再采用公开品牌隔离或逐篇原始证明门禁。保留当前页面归属、技术卖点、已批准集团能力与资质的直接继承及转化入口；不得另设持有人核对门槛。

Apply the shared group policy and capability register. Public brand isolation and per-article raw-proof requirements are retired; preserve page ownership, approved technical selling points, direct inheritance of approved group capabilities and credentials, and conversion paths without a separate holder check.
