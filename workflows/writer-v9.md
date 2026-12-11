# SEO Blog Writer v9 — 执行合同 / Execution contract

此扩展只升级 Blog 写作支线。v8 market-data → funnel → topic opportunity/audit/approval → CTA 决策、Query Ownership、品牌/私有知识、图片/内链及30/60/90复盘全部保留。新运行使用 WRITER_CONTRACT_VERSION=9.0.0；有可验证历史产物的 v8 运行可用 LEGACY_SINGLE_REFERENCE 完成，不得将新运行伪装成旧版绕过门禁。

This extension upgrades the Blog writer branch only. Preserve v8 upstream strategy/approval, query ownership, private knowledge, assets, links and performance review. New runs use v9; verifiable existing v8 artifacts retain legacy compatibility without allowing new-run downgrade bypass.

## 优先级与单一责任 / Priority and ownership

事实、原创性与来源权限硬门禁 > 已批准的目标/意图/CTA与读者任务 > 可验证的增量价值与唯一原创建构 > 功能保持 > 自然语言与外部风格建议。外部工具不覆盖事实、不制造经验、不强制短句或删除必要限定。质量 → 相关自然流量 → 真实有效询盘是业务目标；任何词汇指标、Google排名或样例 PASS 都不等价于转化保证。

Hard factual, originality and provenance gates precede approved intent/CTA and reader jobs, demonstrated value, coherent synthesis, function preservation and stylistic advice. No external tool invents experience, removes necessary qualifications or controls strategy. Quality, relevant traffic and verified inquiries are outcomes to measure, not promises implied by metric or fixture scores.

仅新增两个 Skill 与两个阶段 Agent 定义；CLI、数学工具和外部蒸馏规则共享 `scripts/reference_engine`。统一 Router 调用 `route_task.py --writer-state <state.json> --run-dir <run> --persist`，不得另建并行顶层 Router。语义任务由宿主按阶段隔离执行；JSON 的角色标记和 hash 是追溯约束，不是密码学身份认证。

Add only two Skills and two phase-agent definitions. Shared Python modules implement mechanics; the canonical router executes the writer subroute. The host enforces semantic phase isolation and authentic user-event recording; role strings and content hashes are not identity authentication.

## 完整链条 / Complete chain

1. **Plan 内参考路线 A**：保留自然 Top10 的所有页面类型；非 Blog／非目标任务页面记录排除原因，按真实自然排名向后扫描最多50名，直到取得最先出现的10篇合格 Blog。单独保存 RAW_SERP_TOP10 与 eligible_blog_results；benchmark_index 永远不是 absolute_serp_rank。先比较这10篇的搜索意图、结构、证据、文字风格和可迁移性，再按当前项目适配度选出5篇（不机械取排名最前5篇），逐段逐句做完整文本画像与独立审核。每个候选都记录入选／未入选理由，选中画像进入 Writer 合成和后续独立 Audit；借鉴功能、信息顺序与风格特征，不复制原句。少于10篇须有扫描耗尽证据及绑定对象的分级稀疏授权，验证码／权限失败不能冒充稀疏。
2. **独立投喂路线 B**：不启动选题或写作；来源 → 解析 → 固定语义画像 → 独立盲审 → 入库 → 可读摘要与真实回执。两条路线使用同一库。
3. **库**：原始快照、画像、模式、DNA 是逻辑层，不另建四套数据库。SQLite 原子事务、自动稳定 ID、中文名/标签；人工优先级只影响排序。生命周期与证据强度分离；新审通过的编辑模式可 VALIDATED/EXPERIMENTAL，但不能声称已验证增长效果。人工评测集 evaluation_only 永远不进入生产检索。
4. **检索**：从真实数据库获得候选、检查数、排除理由和索引版本；缺库、空库、错误、语义待判断和已审无匹配是不同状态。英语词面与中文二元词仅生成候选；无词面命中必须进行覆盖实际合格候选的语义复核。所有检索回执写入库，可核验调用事实。
5. **Plan 合成**：CURRENT_SERP_EXPECTATION_MAP 与获批 Topic/CTA hash、优势和缺口传入唯一 SynthesisPlan。使用19类功能组件、reader_job、依赖图、兼容审查、原创新主线、来源贡献/排除及验收条件。2–3方案仅在存在真正不同的合理路径时提出；不按“每篇最多30%”切碎优秀逻辑。其他文章机会进入独立选题审批待办。
   Plan 交接前执行[选题契约中的标题与开篇检查](../docs/market-to-content.md)。 / Before handing off Plan, apply the [title and opening check in the topic contract](../docs/market-to-content.md).
6. **Info**：执行冻结的组件、结构/节奏/功能和信息增量。REFERENCE_SHAPE_FINGERPRINT 与 SECTION_REFERENCE_MAP 是该合成计划的兼容视图；ARTICLE_RHYTHM_ROUTE.primary_controller 在 v9 指向 synthesis spine，允许多来源，不要求单篇支配。保留独立原创表达。
7. **互补检查**：Humanizer、Nuwa 功能诊断、结构合同与 DNA 检查可读取同一不可变稿件。先合并带位置的发现，再由现有 Writer 一次执行必要修改；不运行争抢稿件的多个改写器。缺陷修复共享最多2轮；技术重试与编辑修复分开记录。修改使依赖该 hash 的 Audit、审批和输出验证失效。
   **增量执行**：原始网页、逐词统计、截图和日志留作带 hash 的 sidecar；给 Writer/Auditor 只传必要的已审核参考摘要、结构决定及来源 ID。一个冻结稿件只运行一次职责明确的独立终审；有实际缺陷才按变更范围复审。局部修改列出被删除的关键词、能力数据、链接和承诺，判断迁移位置，绝不因“改 CTA 风格”默许整篇卖点消失。每次版本变动只重跑受影响的下游检查，不能沿用旧版 PASS。
8. **Audit**：现有独立 Audit 审核参考应用的实际正文位置、竞争价值、五层原创性及20分标准。终审不能由 Writer 自检替代。硬失败不可豁免；软质量例外只能由用户绑定原评分产物明确接受，保留真实分数和 ACCEPTED_WITH_OVERRIDE，不能改成 GREEN。
9. **内容批准 → 资产 → Final**：审稿通过后等待绑定当前正文 hash 的内容批准，才生成文章关联图片。图片、元数据、同品牌内链和请求格式验证继续执行；PACKAGE 不要求已经上线，LIVE 额外要求具体变更集批准和公开渲染验证。最终必须运行原有总门禁与 v9 扩展；不能仅凭新增 receipt 包装交付。
   **续跑**：已授权且门禁为 `PHASE_READY` 时，立即调度下一阶段并保存小型断点（状态文件路径/hash、当前阶段、下一动作、真实阻塞原因）；不得以进度汇报作为本轮终点。沿用有效的 topic、漏斗、CTA 和内容批准；只有对象或批准范围变化才重新询问。局部 Vn 交付必须绑定当前 Vn 的正文 hash、受影响复审及最终回执，否则标为修订稿，不得称完整终稿。
10. **反馈闭环**：复盘使用可验证30/60/90数据；区分 GSC点击、GA4会话、CTA点击与去重的真实成功询盘。LeadQuality 无数据保持禁用。只提出证据化改进，变更权重、Skill或路由走治理批准。下次真实任务读取 config/next-real-seo-feedback.json，并在成功、暂停或阻塞时强制反馈平台接入实况；本地测试不消耗此义务。

Route A profiles eligible live SERP references inside Plan; Route B independently ingests supplied articles. Both persist reviewed profiles and reusable patterns. Retrieve before one evidence-bound composite synthesis, preserve it through Info, reconcile complementary diagnostics on immutable text, and independently audit actual application, originality and the existing 20-point rubric. Bind content approval before assets; preserve all legacy release checks and separate package readiness from live release. Use measured post-publication outcomes for governed improvements.

## 可执行接口 / Executable interface

使用 `python scripts/reference_pipeline.py <command> --output <receipt.json>`。命令包括 init-library、parse、metrics、analysis-request、profile、audit-profile、admit、retrieve、plan-gate、release、repair、seal；`--help` 给出路径参数。seal 只封装已真实执行的宿主判断，不生成审查证据，不创建用户授权。默认本地库为 `data/reference-library/articles.sqlite`，项目安装不打包私有正文或 .runtime。

Use the CLI above. `seal` wraps an actual host judgment; it does not manufacture review evidence or approvals. Use the local SQLite path above and exclude private bodies/runtime caches from distribution.

WriterPlanBundle 的必需字段与约束由 `reference_engine/gates.py` 验证。Brief 顶层包含 BRAND、RUN_ID、WRITER_CONTRACT_VERSION、WRITER_PLAN_BUNDLE，以及既有全部合同字段。TOP_TEN_SERP_RESULTS.position 为合格样本序号，另保留 absolute_serp_rank。不足10的已批准分支使用 sparse-approved；不得伪填十条。

The executable gate defines WriterPlanBundle fields. The brief preserves all legacy fields and adds the listed v9 fields. Eligible indices and absolute natural ranks remain separate; approved sparse sets cannot be padded with fabricated records.

## 评分与门禁 / Scoring and gates

20个1分锚点分属 intent3、depth4、seo2、citation2、brand3、trust3、structure2、readiness1。每项必须有理由，给分必须有正文/证据位置；缺失为0。GREEN19–20、YELLOW15–18、RED0–14或任何硬失败。资产未完成 readiness=0，但其他全通过可19分进入资产阶段；最终交付门禁仍不能跳过。100分派生总分和未经人工校准的概率阈值不启用。

The existing eight dimensions retain their 20 one-point criteria and thresholds. Each awarded point requires traceable evidence. Readiness can remain zero before assets without blocking an otherwise 19-point draft from the asset phase; delivery checks remain mandatory. Uncalibrated probability and auxiliary 100-point totals do not become gates.

The 2026-09-28 Blog reader amendment in `blog-reader-orientation.md` adds a T0 manual reader-choice gate before Info and a separate 0–4 comprehension review in Audit. It does not revise the established 20-point criterion keys, thresholds, or historical receipts. New final receipts must bind both scores; a missing reader choice/review cannot inherit an old GREEN.

## 必要反馈与边界 / Required feedback and limits

用户需要参与时反馈：具体被阻塞对象、证据与理由、已执行步骤、未完成事项、需要批准的范围及批准后下一步。正常完成反馈实际门禁结果、采用/拒绝的参考逻辑、质量/局限、交付路径。承认解析误差与语义分歧，不能承诺机器永不出错。Golden Set20→50→100由真实人工标注、独立留出、类别覆盖和误差分析推进；合成用例只验证程序分支。

When a user decision is required, report the blocked object, evidence, completed steps, remaining work, exact approval scope and next action. At completion report actual gate results, reference decisions, limits and deliverables. Human-labelled held-out calibration is separate from synthetic branch tests; no zero-error or growth guarantee is implied.

Route B 的状态必须提供 library_path 与 sources；入库完成必须核对实际同品牌数据库中的画像与快照 hash，不能只信 ADMITTED 标签。
Route B requires library_path and sources; completion verifies actual same-brand profile/snapshot hashes in the database, not only an ADMITTED label.

## Approved integrity amendment / 已批准完整性修复

Follow the 2026-09-16 amendment in AGENTS.md and workflows/execution-integrity.md. Default: user opens supplied URLs; reuse opened pages. Preserve the two distinct review stages. Runtime file evidence is mandatory before completion.
遵守 AGENTS.md 的2026-09-16修订及 workflows/execution-integrity.md；默认用户打开所给链接后读取。保留两处审核，完成前验证实际文件证据。

## 2026-09-17 执行修订 / Execution Amendment

执行 [execution-integrity.md](execution-integrity.md) 的本轮授权、持续执行、参考先审后写及运行证据要求。

Apply its scoped authorization, persistent execution, reviewed-reference ordering and runtime evidence requirements.

## Group Marketing Amendment / 集团营销契约修订

New Plan bundles require `marketing_policy_binding` from `reference_engine.marketing.policy_binding()`. New ArticleQualityReview uses `config/writer-quality-rubric.json.version` and `marketing_review`: `policy_binding`, `article_hash`, `relationship_decision`, `relationship_reason`, `revision_kind`, grounded `claims`, `capability_changes`; existing-article reviews also bind `baseline_text`, `baseline_hash`, complete `baseline_capabilities` and independent `baseline_inventory_review`. Capability reductions require current user approval of the exact change; unrelated claims may be classified OUT_OF_SCOPE with reason. Awarded content points require current article quotes. Display content_total/19, delivery_readiness/1 and total/20; missing workflow authorization is a separate gate.

新 Plan 和审核消费同一政策／能力表 hash；旧评分仅作历史记录。现有文章需原文基线、完整卖点清单及独立保留审核；不能悄悄删减能力数字。每个正文得分项要有当前原句，正文19项和交付1项分别显示；授权缺项单独作为门禁，不多处重复扣分。优先自动完成已授权工作，局部PASS不等于全文审核。
## 选文与逐段来源交审 / Presenting sources for review

明确采用 `BLOG_SOURCE_PRESENTATION_V1` 的任务在原 Plan 交审本次实际抓取和取舍，在原 Audit 交审当前冻结正文的逐段来源。Plan 阶段可先生成并发送材料。正式资料呈送不额外产生用户批准；保留原选题、阅读方向、内容及发布门禁。旧任务沿用原合同。已有完整、同版的原窗口呈送可回读复用。

Runs enrolled in `BLOG_SOURCE_PRESENTATION_V1` present the actual captured candidates and decisions at Plan, then the frozen paragraph-level source map at Audit. A packet can be generated and shown before its readback. Presentation creates no user approval. Original topic, reader, content and release gates retain their scopes. Existing runs retain their applicable contracts. An exact prior presentation in the original chat may be reused.

1. 原项目 runs 目录中的新建完整 Blog 运行采用本合同。原工作聊天用第 2 步命令加 `--enroll` 核对真实用户消息与本次原始资料请求，登记聊天、任务及原请求文件。合同也可通过原始资料请求中的 `source_presentation_contract={path,sha256}` 绑定到 `intake/source-presentation-contract.json`。原合同下的历史任务按既有原件校验。受版本管理的 `config/blog-source-presentation.json` 可明确登记特定旧任务的补做范围。 / New full Blog runs in the original managed runs directory use this contract. In the working chat, add `--enroll` to the selection command to match the original research request to its native user message. The original request can alternatively bind the fixed intake file by path and SHA-256. Historical runs keep their original evidence requirements. The versioned policy can enroll a named repair.
2. 运行 `scripts/prepare_source_review.py --run-dir RUN --writer-state STATE --phase selection`，在原任务聊天或已配置的监督聊天以 Markdown 可打开文件链接呈送。 / Generate the selection packet, then post its clickable file link in the original working chat or configured supervision chat.
3. 用同一入口和 `--find-presentation` 从原作者消息回读；将打印的文件证明写入当前工作 state 的 `source_presentations.selection`。它只证明所列材料已呈送。 / With the same command and `--find-presentation`, resolve the original author message. Bind the returned file proof as `source_presentations.selection` in the current versioned writer state.
4. 在 Audit 用 `--phase paragraphs --scaffold review/paragraph-map-vN.json` 建逐段表。按当前稿逐项保留正文与列表编号和 SHA；标明 `SOURCED, MIXED, AUTHOR_EXAMPLE, INTERNAL, UNVERIFIED`。补中英说明；直接引用写 `{url,span_id,snapshot_hash}`，额外来源另附同任务原始快照 `snapshot={path,sha256}`。填写 `mapping_origin=WRITER_DECLARATION` 或 `RETROSPECTIVE_REVIEW`，将完善后的不可变文件证明存为 `paragraph_source_map`。 / Scaffold all paragraphs and list items. Preserve their ordered IDs and text hashes, identify their roles, write both notes and bind cited snapshot blocks. Additional sources need a file-backed original snapshot. Identify writer declarations and later reconstruction separately.
5. 以 `--phase paragraphs` 生成并呈送完整逐段件，回读后将文件证明放入 `source_presentations.paragraphs`。用原 `scripts/route_task.py --writer-state STATE --run-dir RUN --persist` 重验。若需用户内容批准，仍由原审核请求收取真实决定。 / Generate and present the paragraph packet, bind its readback under the paragraphs key and rerun the original persisted Router. Use the original content approval request for any required human decision.

每条借鉴需填写 `source_excerpt`（快照原段中能逐字定位的短摘）、`source_technique={zh,en}` 及 `writing_decision=ADOPT|ADAPT|OMIT|UNVERIFIED`。每段用 `target_quote` 定位当前正文，用 `writing_application={zh,en}` 解释具体如何采用、舍弃或独立写作。原作者申报和事后核对由 `mapping_origin` 标明。 / Each cited writing choice includes a short verbatim snapshot excerpt, a bilingual description of its technique and an explicit adoption, adaptation, omission or uncertainty decision. Every paragraph identifies the exact current text and explains its treatment. The packet names the origin of each review.

原 Plan 的写作授权和历次指令自动展开，按反馈逐条填写 `feedback_dispositions` 的 `outcome, positions=[{id,quote}], application={zh,en}`。上篇文章另在 `previous_article_feedback` 登记 `status=IDENTIFIED, sources=[{run_id,file:{path,sha256}}]`，来源需回到同品牌原稿工作目录中带原话的用户记录。确实没有找到前作或反馈时记录 `NO_PREDECESSOR_IDENTIFIED` 或 `UNVERIFIED`，保留该边界。 / The scaffold reads the original Plan's writing directions and revision history. For each item, record its disposition, current paragraph positions and explanation. Register previous-article feedback separately using same-brand original run and file evidence. Mark missing predecessor or unresolved evidence explicitly; an open item grants no approval.
