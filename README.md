# Manufacturing Content Pipeline

## Blog Agent v9.0.0 / Blog Agent v9.0.0

当前路由器、阶段 Skills、验证器和测试位于仓库根目录。公开安装包见下方，使用时在本地提供证据、批准及可选平台配置。

The current router, stage Skills, validators and tests live at the repository root. The standalone Skill is available below. Supply evidence, approvals and any optional platform configuration locally.

## 可公开安装的 Blog Agent / Public Blog Agent

[下载 v2.0.0 / Download v2.0.0](packages/manufacturing-blog-agent-v2.0.0.zip) · [SHA-256](packages/manufacturing-blog-agent-v2.0.0.sha256)

独立、无企业资料的 Blog 写作 Agent 位于 [packages/manufacturing-blog-agent](packages/manufacturing-blog-agent/README.md)。对应 ZIP、逐文件哈希及安装说明均在 `packages/`。该发布包是独立的可复用 Skill，使用时由使用者在本地提供品牌、证据和授权。

The company-neutral Blog writing Agent is in [packages/manufacturing-blog-agent](packages/manufacturing-blog-agent/README.md). Its ZIP, file hashes, and install instructions are in `packages/`. This is a standalone reusable Skill; users supply brand settings, evidence, and approvals locally.

这是 XMAKE / PlasticHubs 制造业内容的统一项目。它把原 `Plan`、`Info`、`Aduit`（兼容旧拼写）和 `B2B机加工生图` 四个项目整合为一个有顺序、有契约、有上下文隔离的执行系统。

This is the canonical XMAKE / PlasticHubs manufacturing-content project. It combines the former Plan, Info, `Aduit`-named Audit, and B2B image projects into one ordered, contract-driven, context-isolated system.

## 工作流 / Workflow

`Market Data → Funnel → Topic Opportunity → Independent Topic Audit → Topic Approval → CTA → Plan (v9) → Reader Orientation → Info → Independent Audit → Content Approval → B2B Image → WordPress Image Metadata → Final Output → 30/60/90-day Performance Review`

Audit 可把有问题的文章退回 Info 做定向修订；修订后必须重新 Audit，才能进入图片和最终输出阶段。

Audit may return a defective draft to Info for targeted repair. The revised artifact must pass a new Audit before image generation and final output.

## 入口 / Entry points

将仓库根目录作为 Codex 工作区打开。执行入口是 [Manufacturing Content Pipeline](skills/manufacturing-content-pipeline/SKILL.md)。

Open the repository root as your Codex workspace. Start at the [Manufacturing Content Pipeline](skills/manufacturing-content-pipeline/SKILL.md).

四个旧项目仍可作为入口，但其 `AGENTS.md` 只负责把任务转交给本项目。旧规则完整备份为 `AGENTS.legacy.md`，原始执行资产也保存在 `data/raw/legacy-projects/`。

All four legacy workspaces remain valid entry points. Their `AGENTS.md` files delegate to this project; former instructions are retained as `AGENTS.legacy.md`, and source execution assets are preserved under `data/raw/legacy-projects/`.

## 隔离模型 / Isolation model

- Orchestrator 保留完整路由状态；阶段 Agent 只接收声明过的输入。
- Plan、Info、Audit、Image 和 Final Output 使用不同工件命名空间。
- 私有证据不会自动进入公开文章或图片文字。
- 旧项目快照不会自动加载。

- The orchestrator retains route state; phase agents receive only declared inputs.
- Plan, Info, Audit, Image, and Final Output use separate artifact namespaces.
- Private evidence never flows automatically into public copy or image text.
- Legacy snapshots are not auto-loaded.

## 验证 / Validation

```powershell
python -m pip install -r requirements.lock --target .runtime/validation-deps
python -m pip install python-docx Pillow
pwsh -File scripts/install_writer_runtime.ps1 -Python python
python scripts/validate_project.py --skip-legacy-adapters
python extensions/agentic-seo/scripts/validate_extension.py --project-root .
python -m unittest discover -s tests -p "test_*.py"
```

同步 Skill 发现镜像：

Synchronize skill discovery mirrors:

```powershell
python scripts/sync_mirrors.py
```

能力保存证明见 `docs/capability-preservation-matrix.md` 和 `data/processed/source-capability-inventory.json`。

See `docs/capability-preservation-matrix.md` and `data/processed/source-capability-inventory.json` for capability-preservation evidence.

