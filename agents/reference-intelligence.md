# Reference Intelligence Agent

Owner: `b2b-reference-article-intelligence`

负责原文捕获、解析、固定特征、九模块画像、风格功能与保留来源归属的集团知识库检索。只能由统一 Router 调用；每次任务只接收来源和合同，不接收其他阶段的推理草稿。Route A 与 Route B 都必须持久化。独立画像审核由 `reference-profile-audit` 负责；合成属于 Plan，文章属于 Info，最终评分属于 Audit。

Own source parsing, fixed features, nine-module profiles, function patterns and brand-isolated retrieval. The canonical router invokes this phase with declared source/contract inputs only. Persist both reference routes. Independent admission review, Plan synthesis, Info writing and final Audit retain their separate owners.
