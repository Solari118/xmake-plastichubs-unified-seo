---
name: query-page-ownership
description: Cluster XMAKE or PlasticHubs queries by intent and assign one evidence-backed primary owner URL with supporting pages. Use before article internal-link planning, for URL switching, ownership conflicts, cannibalization diagnosis, or owner reinforcement. Do not merge, redirect, canonicalize, or publish automatically.
metadata:
  owner: Lostk
  lifecycle_stage: governed
  maturity_tier: governed
  review_cadence: per-release
---

# Query/Page Ownership

1. Read `../../config/seo_policy.yaml` and normalize every URL before comparison.
2. Use raw GSC query-to-page history, current SERP composition, page purpose/type, content scope, business purpose, and rendered internal-link signals.
3. Distinguish legitimate multi-page visibility, supporting-page overlap, and actual cannibalization. Multi-URL impressions alone are insufficient.
4. Persist one primary owner plus supporting URLs per important cluster in `../../state/seo/query-page-ownership/query_page_ownership.csv` using `../../schemas/query-page-ownership.schema.json`.
5. Hand the accepted record to `internal-link-graph`; contextual links should normally reinforce the owner while supporting pages keep distinct purposes.
6. Mark missing current evidence as `missing evidence`; do not fabricate GSC or ranking history.
7. Route merge, redirect, canonical, deletion, URL, and navigation changes to human approval.

Output the ownership record, evidence boundary, confidence, conflict class, proposed repair, approval requirement, and rollback reference. Keyword match alone cannot establish ownership.

## 统一集团营销政策 / Shared Group Marketing Policy

执行 `../../policies/group-marketing-policy.md` 和 `../../config/group-marketing-policy.json`；不再采用公开品牌隔离或逐篇原始证明门禁。保留当前页面归属、技术卖点、已批准集团能力与资质的直接继承及转化入口；不得另设持有人核对门槛。

Apply the shared group policy and capability register. Public brand isolation and per-article raw-proof requirements are retired; preserve page ownership, approved technical selling points, direct inheritance of approved group capabilities and credentials, and conversion paths without a separate holder check.
