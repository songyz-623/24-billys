# 24 Billys v2 命令与协议速查

CLI 支持两种调用方式，底层完全等价：
1. **友好命令行模式**（推荐人类与 Agent 直接使用）：`billy <子命令> [参数]`（加 `--json` 返回纯 JSON）
2. **JSON stdin 协议模式**（适合脚本与 Hooks）：`printf '{...}' | python3 billy_cli.py <op.name>`

所有角色参数均支持传 **角色名**（如 `设计师`）或 **稳定角色 ID**（如 `role_xxx`）。

---

## 1. 高层主循环命令（最常用）

| CLI 命令 | JSON 操作名 | 作用 |
| :--- | :--- | :--- |
| `billy init [--split-mode ask\|auto] [--style pragmatic\|balanced\|immersive] [--lang auto\|en\|zh-CN\|...]` | `scope.enable` | 初始化项目 `.billy/`（支持设置 9 国语言偏好，自动无损迁移旧版 v1 数据） |
| `billy scan [--apply] [--only 角色1,角色2] [--max 4]` | `project.scan` | **项目扫描**：零 Token 扫描技术栈与目录，输出建队提案；加 `--apply` 一键创建角色并写入共享技术栈记忆（幂等可重跑） |
| `billy status` | `status` | 查看项目角色数、有效记忆、待办交接、草稿技能与检索模式 |
| `billy config [--split-mode ...] [--style ...] [--lang ...] [--budget 2500] [--spotlight-timeout 30]` | `scope.config` | 查看或更新 `.billy/config.json` |
| `billy route --task "<任务>"` | `workflow.route` | 零成本本地路由：评估已有角色匹配度与分裂建议 |
| `billy brief <角色> --task "<任务>" [--handoff ID] [--budget 2500]` | `workflow.brief` | 按 Token 预算拼装干净的 Subagent 聚光灯开工简报 |
| `billy finish <角色> --task "..." --outcome "..." [--to <角色>] [--deliverable ...] [--risk ...] [--next-action ...] [--remember ...] [--remember-shared ...] [--complete-handoff ID] [--sid ...] [--turn ...]` | `workflow.finish` | 退场一键收尾：关旧交接、发新交接、写总结记忆、记真实对话 ID |
| `billy abort <角色> [--reason "..."]` | `workflow.abort` | 撤灯/取消未完成的并行在岗任务（用于 Subagent 异常断流或手动中止） |
| `billy ui [--port 9871] [--demo] [--no-open] [--stop]` | —（本地实时服务） | 启动单端口多项目「聚光灯（The Spot）」实时看板（默认 `127.0.0.1:9871/<项目名>` 后台常驻，`--stop` 一键停止，`--demo` 启动隔离演练沙箱） |
| `billy dashboard [--out-md ...] [--out-html ...]` | `workflow.dashboard` | 输出项目角色团队与交接链路看板（Markdown / 可离线交互的聚光灯 HTML 快照） |
| `billy migrate-v1` | `scope.migrate_v1` | 手动触发将旧版 `.billy/skills/24-billys` 或 `.billy/hosts/*` 迁入统一 v2 库 |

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
