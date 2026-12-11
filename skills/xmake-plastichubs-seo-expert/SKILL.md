---
name: xmake-plastichubs-seo-expert
description: Internal brand-scope and data-selection coordinator for XMAKE and PlasticHubs. Use only when manufacturing-content-pipeline or a specialist phase requests bounded brand or data-loading support. Do not act as the top-level article router and do not duplicate Plan, Info, Audit, B2B Image, or Final Output context.
---

# XMAKE / PlasticHubs Brand And Data Support

## Owned Job

Resolve the selected public brand, permitted service scope, and minimal approved data sources needed by the requesting stage.

## Rules

- Return a small data-selection record; do not draft, audit, generate images, or package output.
- Keep one publishing owner per artifact; relevant group mentions are allowed. PlasticHubs remains plastic-manufacturing-focused.
- Load only current approved files under `data/raw/` and official/current sources required by the task.
- Do not load `data/raw/legacy-projects/` automatically.
- Historical exact figures, certifications, capacities, lead times, tolerances, and company statistics are not approved merely because they appeared in a legacy prompt.
- Mark missing evidence instead of filling it from memory.
- For article internal-link work, expose only the selected brand's normalized inventory, query-owner record, and current graph pointers. Route ownership decisions to `query-page-ownership` and graph/action decisions to `internal-link-graph`; do not choose targets from keyword match alone.

## Output

Return `BRAND`, `SERVICE_SCOPE`, `APPROVED_SOURCE_PATHS`, `CLAIMS_REQUIRING_VERIFICATION`, `PUBLIC_PRIVATE_BOUNDARY`, and, when requested, `QUERY_OWNERSHIP_STATE` plus `INTERNAL_LINK_GRAPH_STATE`.

## 统一集团营销政策 / Shared Group Marketing Policy

执行 `../../policies/group-marketing-policy.md` 和 `../../config/group-marketing-policy.json`；不再采用公开品牌隔离或逐篇原始证明门禁。保留当前页面归属、技术卖点、已批准集团能力与资质的直接继承及转化入口；不得另设持有人核对门槛。

Apply the shared group policy and capability register. Public brand isolation and per-article raw-proof requirements are retired; preserve page ownership, approved technical selling points, direct inheritance of approved group capabilities and credentials, and conversion paths without a separate holder check.
