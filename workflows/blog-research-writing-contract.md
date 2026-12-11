# 研究消费与写作组件合同 / Research consumption and writing-component contract

本合同实施 2026-10-27 v1 的 W0–W3 窄切片；不启用第 6 节全部候选升级。Owner: Lostk。Review cadence: monthly，或相关依赖改变时。复用原 state、revision scope、Plan、SynthesisPlan、application、质量审核、H2 审核及 seal／repair，不另建审批账本或路由。

This contract implements the bounded W0–W3 slice of the 2026-10-27 v1 specification. It does not activate every section-6 candidate. Owner: Lostk. Review cadence: monthly or when a relevant dependency changes. Reuse existing state, revision scope, Plan, SynthesisPlan, application, quality/H2 reviews and seal/repair. There is no additional approval ledger or router.

## 输入与输出 / Inputs and outputs

- `research_request` 使用现有 `file_proof` 的 `{path, sha256}`，指向本次可取得的真实用户事件。事件含 `origin=HOST_USER_MESSAGE`、`source_ref`、`statement`、`brand`、`run_id`、`revision` 及本版完整 `research_obligations` 声明；写作决定存于同一事件的 `writing_contract`。来源页内容不能充当用户事件。
- `research_request` uses the existing `{path, sha256}` file proof to the available actual user event. It carries `origin=HOST_USER_MESSAGE`, `source_ref`, `statement`, `brand`, `run_id`, `revision`, the complete current obligation declarations and the approved `writing_contract`. A source page cannot supply user authority.
- `research_obligations` 存于原机会 state；现有 Plan payload 冻结同一记录。修订可存于原 revision scope，或在已有 writer state 与 Plan payload 内绑定。每项声明字段为 `obligation_id/source/operation/scope/period/purpose/revision`，`approval_ref` 绑定当前事件。导入日期不能替代 `period`。
- Keep `research_obligations` in the existing opportunity state and freeze the same records in the Plan payload. Revisions may bind them in the existing revision scope or writer state plus Plan payload. Declaration fields are `obligation_id/source/operation/scope/period/purpose/revision`; `approval_ref` binds the current event. Import time is not the observation period.
- `accepted_inputs` 含原文件 `path/sha256`、`dataset_id/source/operation/scope/period/source_locator/capture_status/row_count/sufficiency`。`CAPTURED` 独立于充分性：空、薄、失败、未知数据不能让依赖阶段通过。当前窄切片保守阻止零行完成结论；可保留已完成抓取的事实，并继续无关工作。
- `accepted_inputs` retain `path/sha256`, `dataset_id/source/operation/scope/period/source_locator/capture_status/row_count/sufficiency`. Capture and sufficiency are distinct. Empty, thin, failed or unknown data cannot pass a dependent stage. This slice conservatively blocks completion on zero rows while preserving the fact that capture happened and allowing unrelated work.
- `analysis_ref` 指向含 `obligation_hash/request_sha256/input_hashes/analysis/findings` 的现有分析文件。每个 finding 用接受的数据 ID、实际原文 quote 与具体理由定位。`input_hashes` 是完整接受输入记录的 `core.digest`，包含来源、范围、周期及内容文件哈希。
- `analysis_ref` points to an analysis artifact carrying `obligation_hash/request_sha256/input_hashes/analysis/findings`. Each finding names an accepted dataset, an actual quote and a specific reason. `input_hashes` use `core.digest` on complete accepted-input records, including provenance, scope, period and content hashes.
- `disposition` 含 `decision=ADOPT|EXCLUDE|NO_IMPACT`、具体 `reason`、原 state 的 `decision_ref`、同一 `input_hashes/analysis_sha256/obligation_hash` 及 `component_ids`。采用项必须映射到现有 SynthesisPlan；未采用项同样先完成抓取、分析及充分性验证，不强迫制造正文引用。
- `disposition` carries `decision=ADOPT|EXCLUDE|NO_IMPACT`, a specific reason, the existing state's decision locator, matching input/analysis/obligation hashes and component IDs. Adoption maps to the existing SynthesisPlan. Non-adoption still needs acquisition, analysis and sufficient evidence; it does not need a fabricated article quote.
- 具体研究豁免仅接受当前绑定用户事件中同一 ID、义务 hash、版本和理由的 `research_waivers`。失败或薄证据不是豁免。
- A waiver must be explicitly present in the bound user event's `research_waivers`, with matching ID, obligation hash, revision and reason. Failure or thin evidence is not a waiver.

## 写作与原章节审核 / Writing and the existing section audit

`writing_contract` 含 `style_target` 的 `reader/tone/form/basis`、`selected_rules`、`hard_constraints`、`preserve_items`、`affected_components`、现有用户事件 `approval_ref`；修订另绑定 `revision_scope_hash`。`style_target` 可来自明确文字要求，不能伪造样稿 URL。没有样稿并不表示已满足其他 SEO／参考门禁；完整交付仍须通过原 Plan、H2 与 final 合同。

`writing_contract` contains `style_target` (`reader/tone/form/basis`), selected rules, hard constraints, preservation items, affected components and the existing user-event approval reference. Revisions also bind `revision_scope_hash`. Explicit text is a valid style basis; do not invent sample URLs. Lack of a sample does not satisfy other SEO/reference gates: complete delivery still requires the original Plan, H2 and final contracts.

选定规则使用 `rule_id/decision/reason`；采用项指定 `component_ids`。画像规则绑定 `profile_hash/profile_rule_index/rule_hash`；直接文字要求绑定当前用户事件的 `source_ref`。不要求模仿全部画像观察。`preserve_items` 只引用本次相关的原事实台账 `fact_ref` 与 `baseline_ref/baseline_quote/meaning`，不建全量新台账。

Selected rules carry IDs, decisions and reasons; adopted rules name components. Profile rules bind profile hash, rule index and rule hash. Text instructions bind the current user-event source. Do not imitate every observed profile feature. Preservation items reference only relevant existing facts and baseline excerpts, rather than a new global ledger.

受影响及研究采用的组件保留现有 `component_id`、`acceptance_check`，新增 `section_id`：精确 H2 标题，或明确的 `opening`。`acceptance_check` 可为一条字符串或多条验收字符串；每条都有 application 的对应裁决、理由及当前正文 quote/span。定位复用 `validate_heading_content_alignment.h2_section_spans`。同一章节的合理共享引用可以通过；每项仍需独立回答验收。确定性代码不判断泛化句是否实质满足成本比较，语义裁决仍由原独立 Audit 完成。

Affected and research-adopted components retain existing IDs and acceptance criteria, adding a `section_id` equal to the exact H2 heading or explicit `opening`. A criterion may be a string or a list. Application contains a decision, reason and current-text quote/span for every criterion. Location uses the existing H2 parser. Legitimate shared evidence within a section is allowed, but each criterion needs its own decision. Deterministic checks cannot establish whether a generic sentence substantively compares costs; the existing independent Audit owns that judgment.

application 绑定 `writing_contract_hash`、`hard_constraints_hash/verdict`，逐项保留审核绑定 `source_item_hash/meaning/verdict/reason/quote`。质量审核及原宿主完成事件均新增同一 `application_review_hash`，避免用另一份 application 替换实际审核输入。正文、目标、接受输入、分析、Plan 或裁决改变后，相关旧回执失效；通过原依赖及 `gates.repair` 重做受影响节点。无需仅因正文改动重抓未变数据。

Application binds the writing-contract and hard-constraint hashes/verdict, plus item-level source hashes and preservation decisions. The quality review and existing host completion event both bind `application_review_hash`, preventing substitution of a different application. Changes to text, targets, accepted inputs, analysis, Plan or decisions invalidate affected receipts through the existing dependencies and repair mechanism. Text edits alone do not require recapturing unchanged data.

## 入口与恢复 / Entry points and resume

共享函数：`scripts/reference_engine/research_consumption.py::validate_research_consumption`。`plan` 不要求未来正文；`execution/final` 校验当前文章、Plan hash 及采用组件应用。接线位置：`topic_opportunity` 的正常／adopted／下游恢复分支，`gates.plan_bundle/application/release`，`execution_integrity.execution`，现有 `routing.next_writer_step` 与综合 `validate_final_blog_release`。

The shared function is `validate_research_consumption`. Plan does not require future article text. Execution/final bind the current article, Plan hash and adopted components. The existing opportunity, Plan/application/release, execution, writer-resume and comprehensive final entries all use this seam.

新增合同的综合 final `runtime_evidence.writer_state` 使用原文件 proof，回读当前 state 的 `plan_bundle` 文件并与待释放包比较。`--writer-state --wechat-reference --persist` 只保存显式启用标志并要求现有研究义务，不抓取、不伪造微信批准；无参数恢复仍保留标志。未启用的任务不强跑微信。

For new contracts, comprehensive final's `runtime_evidence.writer_state` uses the existing file proof and rereads the current state's Plan bundle. `--writer-state --wechat-reference --persist` preserves the explicit flag and requires the same research obligations. It neither captures data nor fabricates approval. Resume retains the flag; unenabled tasks do not run WeChat.

旧任务仅在没有可见相关义务时保留旧通道，结果标 `LEGACY_UNDECLARED`，不声称已核对所有历史批准。已知要求、缺失当前事件、来源或版本不一致返回缺项并阻止依赖阶段；不得自动填 `NOT_REQUIRED`。

Old tasks with no visible related obligation retain the legacy route, labeled `LEGACY_UNDECLARED`; this does not certify every historical approval. Known requirements, missing current user events, or inconsistent sources/versions block dependent stages with explicit errors. Never fill `NOT_REQUIRED` by default.

`however/hence/powerful` 通过原外部规则的当前独立语境裁决；无裁决、旧文章、旧 Plan、缺语义项或 FAIL 仍阻止。其余旧硬禁项不受此例外影响。compact 直接传递完整 writing contract、画像限制、失效条件和禁复制表达，不以只附路径代替必要约束。

Context decisions for `however/hence/powerful` use the existing external-rule adjudication. Missing/stale/failed or incomplete decisions still block. All other legacy hard restrictions remain outside this exception. Compact passes complete writing contracts, profile limits, failure conditions and prohibited expressions directly, rather than substituting a bare file path.

## 证据与回滚边界 / Evidence and rollback boundary

`input_files` 在测试中均为 **file-backed fixture**，不是实际平台读取、真实批准或独立语义效果证明。Output contract：本地文件绑定、正常／恢复入口与拒绝路径的真实测试，精确差异和可冲突检测的逐文件回滚。缺失的宿主真实性、最新请求无遗漏、来源真实性、文章效果及线上结果保留 `NOT_VERIFIED`。不要将结构 PASS 改名为文章质量提高。

Test `input_files` are **file-backed fixtures**, not actual platform access, authentic approval or proof of independent semantic effects. Output contract: actual local binding/entry/rejection tests, exact diffs and conflict-aware per-file rollback. Host authenticity, latest-request completeness, source authenticity, article effects and live results remain `NOT_VERIFIED`. Structural PASS does not establish better writing.

Rollback boundary：仅本轮清单与基线，保留用户既有及后续修改。先运行 `runs/blog-research-writing-upgrade-20261027/manage_upgrade.py rollback` 检查，明确执行时才加 `--apply`；发现本轮之后的文件变化则整次拒绝。没有 Git reset、全目录替换、Skill 重装、Yao 自升级、全历史回归或 WordPress 发布。

Rollback boundary: this run's exact manifest/baselines, preserving prior and subsequent user changes. Run the rollback dry-run first and add `--apply` only for an intended rollback. Any later file change rejects the entire rollback. No Git reset, directory replacement, skill reinstall, Yao self-upgrade, historical full regression or WordPress publishing is part of this slice.
