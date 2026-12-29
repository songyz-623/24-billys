# 24 Billys v3 命令与协议速查

CLI 支持两种调用方式，底层完全等价：
1. **友好命令行模式**（推荐人类与 Agent 直接使用）：`billy <子命令> [参数]`（加 `--json` 返回纯 JSON）
2. **JSON stdin 协议模式**（适合脚本与 Hooks）：`printf '{...}' | python3 billy_cli.py <op.name>`

所有角色参数均支持传 **角色名**（如 `设计师`）或 **稳定角色 ID**（如 `role_xxx`）。

---

## v3 交付与恢复协议

常用入口只有 `init`、`scan`、`status`、`resume`、`ui`、`doctor`。以下命令适合 Agent 或需要精确控制时使用。把 `--project 路径` 和 `--host codex` 等全局参数放在子命令前。`--json` 可放在任意位置。CLI 的连字符参数对应 JSON 中的下划线字段，具体映射见 `scripts/billy_cli.py` 的 `_dispatch_cli`。

### 开始、续做、修改

| 操作 | 参数和行为 |
|---|---|
| `billy --version`、`billy doctor` | 核对实际路径、已发现版本、检索降级、事件证据和异常任务。缓存中的版本不代表正在使用 |
| `billy preflight`、`billy backup`、`billy restore <快照文件名>` | `db.preflight`、`db.backup`、`db.restore`。预检不升级。恢复仅覆盖数据库，角色卡、技能与配置需单独备份 |
| `billy resume [--role 角色] [--task 任务ID] [--context-id 上下文ID]` | `workflow.resume`，默认排除归档。JSON 最多返回 50 项任务及 20 个交接，优先未完成。查询更早工作用 task list |
| `billy task create <角色> <标题>` | `task.create` 建立 pending。可传 `--parent-id`、`--related-id`、`--context-id`、可重复的 `--depends-on`、`--criteria`、`--require-check`、`--require-review`、`--route-reason`、`--kind work/change/correction/redo` |
| `billy task list [--role 角色] [--context-id ID] [--limit 100 --offset 0]`、`billy task show <ID>` | `task.list` 返回 total 和当前页。用 `task.show` 追溯每次执行的来源、结果和证据 |
| `billy task update <ID>` | `task.update`。可修改 `--criteria`、`--feedback positive/negative/unknown`、`--archived` 或 `--no-archived`。用 `--status paused/cancelled --reason ...` 暂停或取消。先暂停再用 `--role` 改派。明确批准后用 `--approve`，改变验收条件会撤回批准 |
| `billy route --task "..."` | 可传 `--role`、`--file`、`--task-id`、`--context-id`、`--sid`。仅确认原上下文可恢复时才给 `--resumable`。决策、执行模式和候选评分独立，分数仅是规则信号。route 不派发或写入任务 |
| `billy brief <角色> --task "..."` | 新任务可传 task create 的建立参数。已有任务仅传 `--task-id` 续做。可选 `--handoff`、`--budget`、`--mode light/continue/isolated/direct`、`--sid`、`--parent-sid`、`--turn`。检查返回的 `truncated` 和实际注入的 `memory_ids` |

### 收尾

`finish` 优先传 `--execution-id`。可用 `--task-id` 指定任务。不要靠角色名判断同名并行工作。未使用 brief 的独立回报可直接创建一次交付，缺少执行 ID 或真实轮次时无法可靠地识别重放。相同执行原样重试返回首次结果，改动参数将报错。已领取的交接由关联任务交付或取消后关闭。只有一张符合条件的入站交接时兼容旧版自动接单，存在歧义时显式指定。

```sh
billy finish "$ROLE" --execution-id "$RUN" --task "$TITLE" --outcome "$RESULT" \
  --deliverable src/Pay.vue --verification passed --evidence "$CHECK" \
  --decision "$DECISION" --to "$REVIEWER" --next-action "$NEXT"
```

- `--status` 可选 delivered（默认）、blocked、paused、failed、cancelled。`--remaining` 可多次提供，仍有必需工作时不能交付。abort 会取消任务，暂停请用 paused。
- `--verification` 为 passed、failed、partial、unverified（默认）或 not_required。未通过的必要检查会阻止交付。要求检查时需要 passed 和非空 evidence。工具检查记录是否齐全，检查由执行者实际运行。可选限制写进 risk。
- 只有用户明确要求时才设置人工验收。缺批准用 blocked。批准后用原 task_id 再次 brief 并核对结果。反馈单独记录，默认 unknown。Stop、关窗口和超时不能结单。
- 真实来源可用 `--sid`、`--parent-sid`、`--turn`，也可成对传入 `BILLY_HOST`、`BILLY_SID` 和可选 `BILLY_TURN`。没有可靠 SID 可离线使用。按 `billy --host <应用> session list --query "..." --offset 0 --limit 50`（session.list）或 `session show <SID>` 查回记录。跳过只阻止同一已知轮次的新增并撤销未提交修订，已存记录另行治理。

### 项目扫描与经验

- `init --json` 返回 onboarding。用 `scan --json` 区分 facts、inferences、提案及共识变化。可选 `--review-budget 4000` 按字符提供不可信摘录。单独阅读有成本，扫描器自身不调用模型。
- 历史导入须先选择元数据中对应的来源，使用 `scan --history-host codex --history-sid "$SID" --consent` 预览。重复同一命令并追加 `--import-summary "$SID=$SUMMARY" --apply` 才写入选定摘要。若未显式加 `--only`，该操作不会接受其他建队建议。
- `memory add` 支持 `--scope user/project/role/task`、`--task-id`、`--expires-at` 与独立的 visibility。用 `memory explain <读者> --query "..."` 或 `--id <记忆ID>` 检查理由和使用记录。`memory adopt <记忆ID> --task-id <任务ID>` 表示确实采用，检索或注入均不自动代表采用。
- 使用 `memory candidates [--role 角色]`、`memory correct <ID> <新结论>`、`memory freeze <ID> [--unfreeze]` 管理经验。用 `persona export <角色> --preview` 检查范围，再用可重复的 `--include-memory <ID>` 选择。省略选择时导出所有符合携带条件的经验。请人工核对自由文本中是否含业务信息。

## 1. 高层主循环命令（最常用）

| CLI 命令 | JSON 操作名 | 作用 |
| :--- | :--- | :--- |
| `billy init [--split-mode ask\|auto] [--style pragmatic\|balanced\|immersive] [--lang auto\|en\|zh-CN\|...]` | `scope.enable` | 初始化项目 `.billy/`（支持设置 9 国语言偏好，可导入 v1 数据） |
| `billy scan [--apply] [--only 角色1,角色2] [--max 4]` | `project.scan` | **项目扫描**：零 Token 扫描技术栈与目录，输出建队提案；加 `--apply` 一键创建角色并写入共享技术栈记忆（幂等可重跑） |
| `billy status` | `status` | 查看项目角色数、有效记忆、待办交接、草稿技能与检索模式 |
| `billy config [--split-mode ...] [--style ...] [--lang ...] [--budget 2500] [--spotlight-timeout 30]` | `scope.config` | 查看或更新 `.billy/config.json` |
| `billy route --task "<任务>"` | `workflow.route` | 零成本本地路由：评估已有角色匹配度与分裂建议 |
| `billy brief <角色> --task "<任务>" [--handoff ID] [--budget 2500]` | `workflow.brief` | 按 Token 预算拼装干净的 Subagent 聚光灯开工简报 |
| `billy finish <角色> --task "..." --outcome "..." [--to <角色>] [--deliverable ...] [--risk ...] [--next-action ...] [--remember ...] [--remember-shared ...] [--complete-handoff ID] [--sid ...] [--turn ...]` | `workflow.finish` | 退场一键收尾：关旧交接、发新交接、写总结记忆、记真实对话 ID |
| `billy abort <角色> [--reason "..."]` | `workflow.abort` | 撤灯/取消未完成的并行在岗任务（用于 Subagent 异常断流或手动中止） |
| `billy ui [--port 9871] [--demo] [--no-open] [--stop]` | —（本地实时服务） | 启动单端口多项目「聚光灯（The Spot）」实时看板（默认 `127.0.0.1:9871/<项目名>` 后台常驻，`--stop` 一键停止，`--demo` 启动隔离演练沙箱） |
| `billy dashboard [--out-md ...] [--out-html ...]` | `workflow.dashboard` | 输出项目角色团队与交接链路看板（Markdown / 可离线交互的聚光灯 HTML 快照） |
| `billy migrate-v1` | `scope.migrate_v1` | 手动触发将旧版 `.billy/skills/24-billys` 或 `.billy/hosts/*` 迁入统一库 |

---

## 2. 角色生命周期（`persona`）

| CLI 命令 | JSON 操作名 | 说明 |
| :--- | :--- | :--- |
| `billy persona list` | `role.list` | 列出所有角色（活跃/休眠、触发词、技能） |
| `billy persona show <角色>` | `role.show` | 查看完整角色卡（背景、能力、边界、性格、技能） |
| `billy persona create <职业> [--do ...] [--dont ...] [--personality ...] [--ability ...] [--trigger ...] [--avatar ...]` | `role.ensure` | 创建或复用稳定职业角色（自动匹配像素形象，也可用 `--avatar` 指定） |
| `billy persona edit <角色> [--background ...] [--do ...] [--dont ...] [--trigger ...] [--model-hint ...] [--avatar ...]` | `role.edit` | 调教角色背景、职责边界、触发词、模型提示或像素形象 |
| `billy persona personality <角色> "<性格>"` | `role.personality` | 手动设定角色性格 |
| `billy persona rename <角色> <新职业名>` | `role.rename` | 保留原 ID 与全部历史，修正角色职业名 |
| `billy persona learn <角色> "<方法>" [--sid ...]` | `role.learn` | 向角色卡追加通用工作方法 |
| `billy persona sleep\|wake <角色>` | `role.state` | 休眠或唤醒角色 |
| `billy persona merge <源角色> <目标角色>` | `role.merge` | **人格融合**：合并能力、技能、记忆、授权、交接与历史 |
| `billy persona delete-preview <角色>` | `role.delete_preview` | 预览删除影响（列出私有数量与可保留的共享记忆 ID） |
| `billy persona delete <角色> [--keep-shared ID]` | `role.delete` | 安全删除角色，可将选中的共享记忆转交比利保留 |
| `billy persona export <角色> [--dest path]` | `role.export` | 导出成熟角色及 `portable` 记忆包到 `~/.billy/library/` |
| `billy persona import <名称或路径> [--as 新职业]` | `role.import` | 将全局库中的成熟角色导入当前项目 |
| （JSON 模式）`{"id":"...","trait":"...","sources":["mem_..."]}` | `role.reflect` | 基于真实决策记忆 ID 沉淀一条有据可查的性格特征 |

---

## 3. 总结性记忆管理（`memory`）

角色读取私有记忆时可设置环境变量 `BILLY_READER=<角色ID>`，CLI 会在入口硬拦截越权访问。

| CLI 命令 | JSON 操作名 | 说明 |
| :--- | :--- | :--- |
| `billy memory add <角色> "<结论>" [--conditions ...] [--tag ...] [--visibility private\|shared\|public] [--category preference\|decision\|pitfall\|fact\|pattern] [--portability project\|portable] [--importance 1-5] [--sid ...] [--supersedes 旧ID]` | `memory.put` | 写入总结性记忆，支持溯源对话 ID 与直接替代旧结论 |
| `billy memory search <读者> "<多词查询>" [--limit 10] [--category ...] [--include-inactive]` | `memory.search` | 多词拆分 + FTS5/重要度/时效加权排序检索 |
| `billy memory list <读者> [--scope all\|private\|shared]` | `memory.list` | 列出当前角色可见记忆 |
| `billy memory share <记忆ID> [同事1 同事2 ...]` | `memory.share` | 精准授权指定同事查看某条私有记忆 |
| `billy memory supersede <旧ID> <新ID>` | `memory.supersede` | 将旧记忆标记为 `superseded` 并指向新记忆 |
| `billy memory consolidate <角色> [--replace ID --summary "..."]` | `memory.consolidate` | 不带 `--replace` 时列出待整理低优候选；带参数时合并压缩 |
| `billy memory forget <记忆ID>` | `memory.forget` | 彻底删除记忆并级联清理无来源的衍生性格特征 |
| （JSON 模式）`memory.revise` / `memory.promote` / `memory.history` | 同左 | 轮次内可回滚修正 / 升格为全局公共方法 / 查看记忆溯源链 |

---

## 4. 交接单（`handoff`）与技能生态（`skill`）

| CLI 命令 | JSON 操作名 | 说明 |
| :--- | :--- | :--- |
| `billy handoff list [--to ...] [--from ...] [--status pending\|accepted\|done\|cancelled]` | `handoff.list` | 查看交接单列表 |
| `billy handoff show\|accept\|done\|cancel <ID>` | `handoff.*` | 查看或推进交接单状态 |
| `billy handoff create --from <A> --to <B> --task "..." --summary "..."` | `handoff.create` | 手动创建结构化交接单 |
| `billy skill scan [--query "..."]` | `skill.scan` | 扫描全主流宿主与本项目已安装 `SKILL.md` |
| `billy skill search "<词>" [--source local\|marketplace\|skills.sh\|github] [--repo ...]` | `skill.search` | 搜索候选外部开源技能 |
| `billy skill acquire <candidate_hash>` | `skill.acquire` | 校验开源许可证并固化不可变快照 |
| `billy skill bind <角色> <SKILL.md路径>` / `unbind <角色> <名>` | `skill.bind` / `skill.unbind` | 直接绑定或解绑本机/项目技能 |
| `billy skill draft <slug> --description "..." --body "..." [--by <角色>]` | `skill.draft` | 角色自生成项目技能草稿（`.billy/skills/_drafts/<slug>/SKILL.md`） |
| `billy skill drafts` | `skill.drafts` | 查看待用户确认转正的草稿技能 |
| `billy skill promote <slug> [--bind <角色>]` | `skill.promote` | 将草稿技能转正至 `.billy/skills/` 并绑定角色 |
| （JSON 模式）`skill.trial.start` / `skill.trial.finish` / `skill.open` | 同左 | 双轨试用验收（`mode="strict"` JSON 精确校验 或 `mode="checklist"` 检查清单验收） |

---

## 5. 会话溯源与回滚（`session` & `history`）

* `billy session skip <sid> <turn>`（`session.skip`）：用户说“这段别记”时跳过本轮并回滚本轮尚未提交的记忆修订。
* `billy session show <sid>`（`session.show`）：查看某次对话中各角色的实际分工与产出的记忆链接。
* `billy session joint <角色1> <角色2>`（`session.joint`）：查询多角色共同参与过的真实会话。
* `session.record` / `role.history` / `history.list` / `history.source`：供 Hooks 与 Codex 原文回查适配器使用。
