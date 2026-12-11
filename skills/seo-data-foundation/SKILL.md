---
name: seo-data-foundation
description: Normalize SEO evidence from GSC, GA4, Semrush, sitemap, PageSpeed, and live SERP into a freshness- and confidence-aware source manifest before strategy or content work.
---

# SEO Data Foundation

Use this skill when an SEO task depends on imported or live evidence.

## Workflow

1. Inventory available sources and record unavailable sources explicitly.
2. Create a source manifest using `extensions/agentic-seo/schemas/source-manifest.schema.json`.
3. Record `source_type`, `data_source`, `fetched_at`, `freshness_status`, `confidence`, and local path or reference for every source.
4. Run `scripts/validate_source_manifest.py <manifest.json>`.
5. Return `PASS`, `WARNING_STALE_DATA`, or `BLOCKED_MISSING_CRITICAL_DATA`.

Do not invent missing metrics. Do not choose keywords, change content intent, or draft articles.

## 统一集团营销政策 / Shared Group Marketing Policy

执行 `../../policies/group-marketing-policy.md` 和 `../../config/group-marketing-policy.json`；不再采用公开品牌隔离或逐篇原始证明门禁。保留当前页面归属、技术卖点、已批准集团能力与资质的直接继承及转化入口；不得另设持有人核对门槛。

Apply the shared group policy and capability register. Public brand isolation and per-article raw-proof requirements are retired; preserve page ownership, approved technical selling points, direct inheritance of approved group capabilities and credentials, and conversion paths without a separate holder check.
