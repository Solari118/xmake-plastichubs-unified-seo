---
name: internal-link-graph
description: Build, compare, validate, and persist XMAKE or PlasticHubs internal-link graphs from rendered crawlable links, query ownership, page priority, and buyer journeys. Use for article internal-link planning, orphan detection, wrong-owner links, exact link actions, new-page release, or post-publication link validation. Do not use fixed link counts or deploy mass links without approval.
metadata:
  owner: Lostk
  lifecycle_stage: governed
  maturity_tier: governed
  review_cadence: per-release
---

# Internal Link Graph

## Owned Job

Maintain the shared internal-link state used by Plan, Info, Audit, Final Output, and Performance Review. This skill plans and validates links; it does not write the article, publish pages, or approve redirects/canonical changes.

## Execution

1. Read `../../config/seo_policy.yaml` and `references/data-contract.md`.
2. Normalize source and target URLs to canonical same-brand identities before joining data.
3. Build `current_graph` from rendered crawlable `<a href>` evidence. Treat WordPress/Elementor as implementation evidence and GSC Links as secondary history.
4. Join the applicable record from `../../state/seo/query-page-ownership/query_page_ownership.csv`; stop at `WAITING_FOR_FRESH_DATA` or `REPAIR_REQUIRED` when owner evidence is missing or conflicting.
5. Build `desired_graph` from page purpose, semantic relevance, owner/supporting relationship, buyer journey, page priority, and available search/business evidence.
6. Emit exact actions matching `../../schemas/internal-link-action.schema.json`; generic “add more links” output fails.
7. Before final packaging or publication, run `../../scripts/validate_internal_link_graph.py --root ../.. --release <receipt>`.
8. After publication, verify rendered anchors, re-crawl affected URLs, append the change log, and preserve approval, backup, rollback, and validation references.

## Gates

- One public artifact uses one brand; public destinations default to the selected brand domain.
- Cards or JavaScript clicks without rendered `<a href>` do not count as graph edges.
- Navigation, breadcrumb, contextual, card, CTA, footer, and template links retain distinct `link_type` values.
- Keyword match alone cannot select a target. Fixed link counts and exact-match-anchor quotas are forbidden.
- Redirect, canonical, deletion, navigation, global-template, and mass-link actions require approval.
- A new page is not SEO-deployed until the release receipt passes ownership, parent hub, inbound/outbound, canonical target, rendered DOM, and re-crawl checks.

## Output Contract

Return current/desired graph paths, ownership record, exact action manifest, validation receipt, evidence gaps, approvals, change-log entry, and rollback boundary. Mark unavailable live crawl, analytics, or ownership data as `missing evidence`.

## Rollback Boundary

Graph updates create versioned successors. Never overwrite the last accepted graph or approval record without a reversible backup reference.

## 统一集团营销政策 / Shared Group Marketing Policy

执行 `../../policies/group-marketing-policy.md` 和 `../../config/group-marketing-policy.json`；不再采用公开品牌隔离或逐篇原始证明门禁。保留当前页面归属、技术卖点、已批准集团能力与资质的直接继承及转化入口；不得另设持有人核对门槛。

Apply the shared group policy and capability register. Public brand isolation and per-article raw-proof requirements are retired; preserve page ownership, approved technical selling points, direct inheritance of approved group capabilities and credentials, and conversion paths without a separate holder check.
