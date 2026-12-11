---
name: b2b-reference-profile-auditor
description: Independently audit manufacturing reference article profiles before library admission or Plan reuse. Inspect the source snapshot in an isolated context first, then compare labels, deterministic metrics, evidence spans, transfer limits and causal claims. Own profile admission verdicts only; final article scoring remains with seo-geo-content-auditor.
metadata:
  owner: Lostk
  lifecycle_stage: governed
  maturity_tier: governed
  review_cadence: monthly
---

# 参考画像独立审核 / Independent profile audit

使用 `../../workflows/writer-v9.md` 与 `../../scripts/reference_pipeline.py audit-profile`。不阅读解析者的推理草稿，不沿用解析者的 context_id，不将自评重复运行称为独立审查。

Use the shared workflow and `audit-profile` command. Do not inspect analyst scratch reasoning, reuse its context ID or label a repeated self-check independent.

1. **盲审阶段**：输入仅含原文 ArticleSnapshot、固定本体和任务范围；自行记录八个标签及原文证据，保存不可变的盲审产物及 context_id。
2. **对照阶段**：随后读取 ArticleProfile，复算确定性指标，逐项核对九模块、数值/限定/单位、完整性、来源、因果边界、风格功能与迁移限制。确认未把“某篇高流量”视为“文风导致高流量”。
3. 对不同判断给原文证据与裁决理由；未解决分歧不得入库。修正分析后重审时保留盲审原始记录，不得把分析者标签覆盖成自己早先的判断。
4. 输出封装的 ProfileReview：producer_role=`reference-profile-audit`、独立 context_id、blind_input_scope=`SNAPSHOT_ONLY`、八标签证据、六项检查及原因、unresolved_findings。CLI 输出 ProfileAuditReceipt；PASS 仅代表此门禁通过，不是经过统计校准的正确率。
5. 不建立第二套最终文章评分，不把 profile 自信分当概率。Golden Set 尚未有独立人工标注与留出测评时，calibration_status 保持 UNVALIDATED；20→50→100 是采样路线，不是自动准确率保证。

First classify the source alone and persist the immutable blind artifact. Then compare the analyst profile, recompute deterministic metrics and inspect evidence, boundaries and transfer functions. Resolve disagreements explicitly without rewriting the original blind record. Emit the declared ProfileReview and retain the CLI receipt. Admission PASS is not calibrated accuracy. Final article scoring remains solely with `seo-geo-content-auditor`; human-labelled held-out calibration is separate.

## 统一集团营销政策 / Shared Group Marketing Policy

执行 `../../policies/group-marketing-policy.md` 和 `../../config/group-marketing-policy.json`；不再采用公开品牌隔离或逐篇原始证明门禁。保留当前页面归属、技术卖点、已批准集团能力与资质的直接继承及转化入口；不得另设持有人核对门槛。

Apply the shared group policy and capability register. Public brand isolation and per-article raw-proof requirements are retired; preserve page ownership, approved technical selling points, direct inheritance of approved group capabilities and credentials, and conversion paths without a separate holder check.
