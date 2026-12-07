# 比利的人格性格 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** 首次见面就能感受到每个职能人格的底色，再次合作时能看到它怎样因共同经历而改变判断。

**Architecture:** 在角色 Markdown 里增加可手改的性格段落，SQLite 保留私有让步经验、发生会话及自动性格注记的依据。实际说话和工作由宿主模型完成。通过本机 Codex 可发现 hooks 的兼容清单交付。

**Tech Stack:** 现有 Python 标准库、Markdown、SQLite、Codex skill 与 hooks。

**Spec:** [人格性格设计](../specs/2026-12-03-billy-personality-design.md)

## Global Constraints

- 职能命名；底色可以由用户指定；自动成长保留手写内容。
- 让步的条件、立场和改变理由按项目与角色隔离；公开工作结论可单独分享。
- 旧角色继续可用，原始对话留在宿主。简短、机器可读等交付格式仍由用户决定。

## Review Focus

旧卡缺少性格时能接活（任务 1）；不同项目的同职能可以有不同个性（任务 1）；跨项目读取全局角色时只见通用内容（任务 2）；遗忘唯一来源后自动注记清理且手写文字保留（任务 2）；本机宿主能够发现并正常报告 hook 信任状态（任务 3）。

---

### Task 1: 卡片及用户指定的性格

**Files:** 修改 `plugins/billy/scripts/roles.py`、`billy_cli.py`，测试 `tests/test_personality.py`。
**Interfaces:** `role.ensure(..., personality?: str)`，`role.personality(id: str, personality: str)`，`role.show(id)` 返回 personality。角色选择时读取选中卡片。用户可以在磁盘直接编辑。

- [x] 写并运行红灯。创建两个项目的「测试」分别带不同设定；验证 `self.assertEqual(card["personality"], user_text)`，无设定的新角色包含自然语言底色，旧卡可补写。
- [x] 实现角色卡读写、角色出生的默认底色、明确改写与已有用户设定保留。
- [x] 运行 `python3 -m unittest discover -s tests -p 'test_personality.py' -v`，确认这些用例通过，再提交。

### Task 2: 分歧与让步的来源和遗忘

**Files:** 修改 `sessions.py`、`roles.py`、`lifecycle.py`、`store.py`（均在插件 scripts 内），扩展 `tests/test_personality.py`。
**Interfaces:** `session.record(..., report.decisions[])` 保存角色立场、最终选择、理由与适用条件；`role.reflect(id, trait, sources)` 从自身的决策经验提炼注记。全局角色默认保留项目内判断；明确提供通用表述时才写入全局卡。用现有 memory.search/get 读取。

- [x] 写并运行红灯。A 让步、B 新条件下使用同一经验；断言另一角色没有命中。用同一条注记的两项来源测试逐条遗忘，最后一项删除时自动文字消失。
- [x] 实现事务写入、来源核验及受管注记清理。保留用户添加或手改的文字。角色不需要改变稳定性格时只记本次经历。
- [x] 运行上述套件及全套 unittest；将跨会话行为测试与存储层测试分项记录，提交。

### Task 3: 角色实际说话和工作、宿主安装

**Files:** 修改 `plugins/billy/skills/billy/SKILL.md`、`references/commands.md`、`tests/test_plugin.py` 及插件清单。
**Interfaces:** skill 根据实际选中的人格和可见经历回答，支持直接反对、因新证据松口、按用户要求只输出 JSON。以 Codex 的 `plugin/read` 与 `hooks/list` 检验实际包。

- [x] 用临时 Codex 安装复现 portable 清单仅发现 skill 的问题，再核对兼容清单能列出三个事件。
- [x] 更新 skill 及指令例子，更新版本。使用两个连续的发布决定评估已安装的角色，并验证机器可读输出。
- [x] 运行全套 unittest、实际安装与独立评审，检查差异后提交。不代替用户批准未受信任的 hooks。

## 验收结果

2026-12-03，本地完整测试 25 项通过，覆盖旧卡、手改底色、共享与私有边界、单源与多源遗忘、自定义工作 skill 升级以及真实 Codex CLI 的清单发现。插件版本为 0.2.0。本机 CLI 使用兼容清单发现了 skill 及三个尚待用户审阅的 hook。

两场独立、使用合成项目的真实 Codex 模型会话读取同一人格库。试验程序为两次运行分别传入隔离的事件标识。第一次「测试」因仅三个内部账号、有值守且能关停而同意试开。第二次换成全量发布、无法单独关停。模型在只收到新条件的情况下回查旧理由，返回可解析的 JSON 并明确反对。SQLite 中同一条私有经验分别关联第一场的 formed 与第二场的 used。试验没有代替用户授信；日常桌面会话的自动投递仍需在用户启用后验证。

独立评审指出三处升级与来源问题，已修复：手改底色时保留不变的自动注记标记；旧卡从经历中成长必须使用带来源的路径；现有自定义工作 skill 和最新随包指令同时可见。
