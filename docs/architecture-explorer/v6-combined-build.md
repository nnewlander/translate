# V6 组合候选构建

共同开发基线为 `67831fb0c55349978d14fc1f935080c847a92818`。组合收录 T4 `d5c154b771d606b7bec920cbf9ffe967f3b5ce84`、T5 `82c364e3c40004c40685ed23e1a1c5616e921fcf`、T6 `111f6110a5e03edc7d1174449bb4fe6e351bed00` 和 Garden 规范 `24b52e20959c4645b9be4acd19bf92a89475ac55` 的适用内容。共享 Garden 按各票的节点和路由改动叠加，视角入口取三票并集，共用页面资产采用 T5 已取消常驻覆盖说明的版本。七模块范围见 [Owner 范围清单](v6-owner-scope.md) 和 [逐模块交接](v6-t6-module-handoffs.md)。

## 双入口

从干净的组合工作树根目录运行。

```powershell
& .\scripts\architecture_explorer\prepare_worktree.ps1
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$python = (Resolve-Path '.venv\Scripts\python.exe').Path
& $python scripts/architecture_explorer/build_v6_combined.py output/v6-built
```

`standalone/index.html` 由原 reviewed CLI 构建，`bundle/index.html` 由默认 bundle 的入口构建。`provenance.json` 记录精确 HEAD、tree、命令、归档输入、派生 State 和产物 SHA-256。重建相同候选时可在新输出目录用 `--assessed-at` 沿用记录中的 State 评估时刻。

构建从仓库内读取 #84、#113、#116、#117、#118 的发布归档，通过现有 v4 读取器校验宿主已经安装的 Anchor，仅对输出目录中的副本重新评估衍生 State。宿主批准资产由原宿主权限流程管理。源码或宿主信任核验失败时构建即停止。构建入口使用同一工作树的应用、配置、快照和 Candidate Fragment。

## 审核准备

开始 Owner 共读前，以计划导入版本重新生成 `explorer-data.json`，向原 `batch_review_cli prepare` 传入 `--import-target-data`。源和目标须是同一干净快照，并产生相同的逐对象 Packet。配置原快照导入、后续组合读取时，两者的版本应分别记录在审核交接中。此检查会在写出待阅清单前返回 `SOURCE_SNAPSHOT` 或 Packet 差异。两次精确确认、Receipt、Approval Anchor、导入预检与安全重试沿用原 v4 工作流。

组合保留原可信决定和各自范围。T4 修订后的「质量异常分诊」已通过两次精确确认并在受审原快照导入。构建从 t116-r2 读取这一批次，以现有 Continuity 判断修订后讲解在当前快照的批准范围。历史 T4 Node 的批准继续绑定原语义。既有两处 428px 首次适配标签穿字按 Owner 已验收记录留档。
