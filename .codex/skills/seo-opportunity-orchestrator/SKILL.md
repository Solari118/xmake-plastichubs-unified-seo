---
name: seo-opportunity-orchestrator
description: Reconcile evidence-backed SEO proposals, expose conflicts, and produce a prioritized candidate action queue without silently changing strategy or writing to canonical project state.
---

# SEO Opportunity Orchestrator

Use this skill for weekly opportunity selection or when multiple SEO agents produce competing recommendations.

## Workflow

1. Accept proposal files that follow `extensions/agentic-seo/schemas/proposal.schema.json`.
2. Reject proposals without provenance, timestamp, confidence, effort, and business value.
3. Deduplicate by brand, target, and action type.
4. Flag conflicting actions for the same target.
5. Rank candidates with transparent inputs; never present the score as predicted traffic.
6. Run `scripts/reconcile_proposals.py <output.json> <proposal.json>...`.
7. Send any search-intent or content-format deviation to `WAITING_FOR_INTENT_APPROVAL`.

Only the approved project router may promote a candidate into canonical execution state. This skill never edits master strategy, articles, skills, or live pages.

## 统一集团营销政策 / Shared Group Marketing Policy

执行 `../../policies/group-marketing-policy.md` 和 `../../config/group-marketing-policy.json`；不再采用公开品牌隔离或逐篇原始证明门禁。保留当前页面归属、技术卖点、已批准集团能力与资质的直接继承及转化入口；不得另设持有人核对门槛。

Apply the shared group policy and capability register. Public brand isolation and per-article raw-proof requirements are retired; preserve page ownership, approved technical selling points, direct inheritance of approved group capabilities and credentials, and conversion paths without a separate holder check.
