# Architecture Explorer V5 T1 本地交接

实施合同为 [Issue #106](https://github.com/nnewlander/translate/issues/106)，父合同为 [Spec #105](https://github.com/nnewlander/translate/issues/105)。固定实施基线是 `dbb1af0ff21541801940ccd6765487e09da64c8c`。分支为 `codex/architecture-explorer-v5-ticket-01`，Worktree 为 `D:/translate/worktrees/architecture-explorer-v5-ticket-01`。

## 产物与体验

- 首次联调在 `output/architecture-explorer/v5-t1-preview/index.html`。当时 Git HEAD 为固定基线，renderer 和构建器来自 T1 工作区。生产者使用原 translate reviewed relationship 构建，以及 ItsDangerous 2.2.0 固定快照。当时的 Chrome 记录存为同目录的 `offline-browser.json`，覆盖 1440 和 480 CSS px、真实局部 View、全图、Evidence 及返回选择页，记录的 HTTP(S) 请求数为零。
- 当前交付从 `output/architecture-explorer/v5-t1-final/index.html` 打开，两个项目各有一个站点子目录、自己的 `explorer-data.json` 和等字节的共享浏览器文件。最终构建输入、Chrome 记录、截图和官方验证日志保存在 `output/architecture-explorer/v5-validation/`。
- translate 原直接入口保存在 `output/architecture-explorer/v5-translate-direct/index.html`。原构建命令成功，正式 Supervisor → Worker 关系为 `APPROVED/current`、`exact-match`，批准范围为 `current-source-snapshot`，含 13 条生产 Evidence。T1 组合产物保留七个顶层模块、63 个 Node、66 条 Relationship、31 个 View 和既有 Source Trail。
- ItsDangerous 的 3 个 Node、2 条关系、3 个 View 和 5 个 Evidence 均来自提交 `096c8d42545d3b68ea21a4f890fb2b2d8979c0bd`。随附两份原始源码文件及 BSD-3-Clause 许可证。正式 CLI 将项目 ID、名称、版本和 Git blob 清单与受信项目清单逐项匹配，随后按原始字节核验 blob 并切出行范围。Candidate 详情显示未审核状态，Source Fact 显示固定提交、仓库相对路径、行范围和源码片段。
- Owner 体验反馈待记录。可从 ItsDangerous 的 Serializer 进入 Signer，再打开 HMACAlgorithm 的源码依据。从任一 View 打开眼睛按钮，再选关系和返回项目选择。translate 可从「生产调度与控制」进入 Worker 启动边界，打开全图中的正式关系并核对批准范围。

## 公共入口

| 边界 | 调用方式 |
| --- | --- |
| 单项目生成 | `python -m booktrans.architecture_explorer.v5 build-candidate --project-directory <project> --output-directory <new-directory>`，通过原 Candidate Fragment、View 定义和 Evidence 引用校验，再通过 `write_site` 输出。实际执行时使用 Worktree 项目解释器。 |
| 组合生成 | `python -m booktrans.architecture_explorer.v5 bundle --repository . --output-directory output/architecture-explorer/<new-directory> --translate-build-args <原 build 的参数>`。`--translate-build-args` 必须放在最后，传入原命令中 `build` 之后的输入选项。组合入口控制输出位置和共用资源，经原 reviewed relationship 生产入口构建 translate，再发布整个暂存目录。 |
| 当前项目数据 | `window.ARCHITECTURE_EXPLORER_DATA.view_projection` 提供 `project`、`source_snapshot`、`root_view_id`、Node、Relationship、View 和 Evidence 索引。所有引用按当前页面的索引解析。组合页翻页后重新装载独立的 Projection。 |
| T2 图面 | `window.ARCHITECTURE_EXPLORER_GLOBAL_VIEW` 提供 `projection`、`canvas`、只读 `bounds`（`x, y, width, height`）、`fit()` 和 `openRelationship(id, opener?)`。关系详情复用当前项目的 Candidate 或正式详情入口。 |
| T3 视口与导航 | 同一对象的 `open()` 和 `close()` 是进入、退出基本全图的入口。首次进入以完整 SVG 边界适应视口，退出后回到同一局部 View。 |

T1 的全图使用通用网格。在 translate 的 1440 和 480 CSS px 全图中，关系线有五处共用水平间隙，指针可能选中叠放的另一条关系。例如从 `tagged-candidate-output` 指向 rendered-document-diagnostic、protected-package-payload-check 和 projected-anchor-roundtrip-check 的三条关系共用一处间隙。可通过键盘聚焦关系或展开全图关系列表选择具体关系。T2 负责正式图面、线段选路和共享线段选择。T3 负责沉浸式手势、全图下钻访问帧及完整视口和焦点恢复。T1 的回到来处按当前局部 View 保留。

## 复现

从 Worktree 根目录运行。原快照和审核状态使用可信历史产物。此次从 `architecture-explorer-retro-r3/output/architecture-explorer/` 读取并逐字节核对，放在当前 Worktree 的同名产物路径。

```powershell
& .\scripts\architecture_explorer\prepare_worktree.ps1
$python = (Resolve-Path '.venv\Scripts\python.exe').Path
$baseDir = 'output/architecture-explorer'
$argsReviewed = @(
  '--snapshot', "$baseDir/t1-delivery-4be1c19/snapshot.json",
  '--mapping', 'architecture-explorer/modules.json',
  '--candidate', 'architecture-explorer/review-inputs/supervisor-worker-857a4b8.json',
  '--review-mapping', 'architecture-explorer/reviews/supervisor-worker.v1.json',
  '--review-source', 'architecture-explorer/reviews/supervisor-worker.source.v1.json',
  '--review-state', "$baseDir/t5-lite/review-state.v1.json",
  '--navigation', 'architecture-explorer/navigation.v1.json',
  '--legacy-node-review-v1'
)
foreach ($fragment in (Get-ChildItem -LiteralPath architecture-explorer/candidates,architecture-explorer/recursive-candidates -Filter *.json -File | Sort-Object FullName)) {
  $argsReviewed += @('--candidate-fragment', $fragment.FullName)
}
& $python -m booktrans.architecture_explorer.v5 bundle --repository . --output-directory "$baseDir/v5-t1-reproduction" --translate-build-args @argsReviewed
& $python scripts/architecture_explorer/generate_reviewed_relationship.py build --repository . @argsReviewed --web-assets architecture-explorer/web --output-directory "$baseDir/v5-translate-reproduction"
```

## 验证与独立审查

- 第一个 Red 证明候选项目构建入口缺失，第二个 Red 证明组合入口缺失。失败输入用例分别验证错归属、缺 Evidence、错快照、自报审核字段及自洽的替代提交。项目边界检查返回具体原因且目标目录不产生站点。
- 单独的同值 ID 浏览器夹具复用真实 translate 构建，提供与其冲突的 Candidate Node、View、Relationship、Evidence ID 和可辨别的源码、名称、导航和可信状态。正式 ItsDangerous 产物使用真实数据。
- Standards 初审发现 reviewed JSON 输入、输出目录别名、全图重叠和 EOF 空行。复审关闭信任、路径和空行问题，基础网格的共享线段记录在上方。Spec 初审发现可替换提交、正式信任入口、Signer 说明和项目专属展示规则四项问题。复审均已关闭。
- 列出完整变更时使用以下固定基线。当前合同及生效基线依旧为 `architecture-explorer/v4` 和 `a46aad8827f8ef04ca6df280c0f15db3dfb4b55a`。实际提交 SHA 使用 `git rev-parse HEAD`，同一输出目录中的最终构建记录可对应到文件哈希。

```powershell
git status --short
git rev-parse HEAD
git log --oneline dbb1af0ff21541801940ccd6765487e09da64c8c..HEAD
git diff --stat dbb1af0ff21541801940ccd6765487e09da64c8c...HEAD
git diff --no-ext-diff dbb1af0ff21541801940ccd6765487e09da64c8c...HEAD
git diff --no-ext-diff HEAD
git ls-files --others --exclude-standard
```
