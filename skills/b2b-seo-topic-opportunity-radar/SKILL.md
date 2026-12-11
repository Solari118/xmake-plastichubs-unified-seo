---
name: b2b-seo-topic-opportunity-radar
description: Discover and compare current manufacturing Blog topics and primary query clusters within an approved funnel; produce evidence, Why Now, scores and a shortlist for independent audit.
metadata:
  owner: Lostk
  lifecycle_stage: governed
  maturity_tier: governed
  review_cadence: monthly
---

# 发现动态主题和核心关键词机会

由唯一主链 router 调用。先读 [执行契约](../../docs/market-to-content.md)，按本阶段职责交付 `candidate`，不得接管其他阶段。使用真实数据与证据引用，未知明确标记；按实际用户决定继续，不伪造批准。

## Execution

Discover and compare current manufacturing Blog topics and primary query clusters within an approved funnel; produce evidence, Why Now, scores and a shortlist for independent audit.

Read [the execution contract](../../docs/market-to-content.md) before running. Use the canonical data/ownership/link components. Emit `candidate` in the versioned run state with file-backed evidence. Run `scripts/topic_opportunity.py state.json --run-dir <run> --persist` from the canonical root and obey its first unresolved dependency. A returned PHASE_READY only authorizes invoking the next specialist; downstream validators still apply.

Do not invent metrics, claims, reviewers or approvals. Store source text privately. Independent audits need separate reviewer/producer records and current candidate hashes. Report only decisions, evidence and concise reasons, never hidden reasoning.

## Boundary / 边界

No website rebuilding, publishing, outreach, credentials storage or Lead Quality scoring. Article writing belongs to Info; article audit belongs to the existing auditor. 用户选择保留，低商业分覆盖不改变事实或原分。

## Output contract / 输出契约

Run ID, stage artifact/version, evidence references, original scores or intervals, missing evidence, relevant approval, findings and next route. Owner: Lostk; review cadence: monthly; input_files: declared run evidence and state; rollback boundary: immutable successor artifacts plus local upgrade baseline.

## 统一集团营销政策 / Shared Group Marketing Policy

执行 `../../policies/group-marketing-policy.md` 和 `../../config/group-marketing-policy.json`；不再采用公开品牌隔离或逐篇原始证明门禁。保留当前页面归属、技术卖点、已批准集团能力与资质的直接继承及转化入口；不得另设持有人核对门槛。

Apply the shared group policy and capability register. Public brand isolation and per-article raw-proof requirements are retired; preserve page ownership, approved technical selling points, direct inheritance of approved group capabilities and credentials, and conversion paths without a separate holder check.
