# 人格专业技能 Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** 使职能人格能自行归纳工作方法，确有缺口时再搜索、试用和复用开源技能。
**Architecture:** 目录负责发现候选；包存储固定内容；宿主按入口实际应用技能；CLI 依据预先登记的期望校验产出并更新角色卡。
**Tech Stack:** Python 标准库、Markdown、JSON、GitHub REST。
**Spec:** [人格的专业技能](../specs/2026-12-03-billy-role-skills.md)

## Global Constraints

不复制角色定义到 SQLite。只有已通过该角色样例的固定包进入 skills。原有手写内容和私有经验保持原来的可见边界。

## Review Focus

旧卡、重试与重复绑定；同一技能多角色共用；同名不同版本；外部来源失败、归档路径与符号链接；全局角色在不同项目之间的技能和试用证据隔离。

### Task 1: 发现与获取

文件为 `plugins/billy/scripts/skill_sources.py` 和 `role_skills.py`。提供 `skill.search(query,source,repo?)` 和 `skill.acquire(candidate)`。

- [x] 验证没有外部技能的旧卡在离线环境仍可归纳能力，保留来源。
- [x] 用本机目录、市场清单及模拟 GitHub REST 测试从索引发现到固定版本的全包获取，验证失败时没有半个已安装包。
- [x] 实现来源适配和按内容去重的只读使用约定，运行专业技能测试。

### Task 2: 试用、绑定与调用

修改 `roles.py`、`billy_cli.py` 及 skill 指引。接口为 `skill.trial.start`、`skill.trial.finish`、`skill.open` 与 `role.show.skills`。

- [x] 用含已知算错金额的报价单做试用，验证错误结果、正确结果、重试、多角色、跨项目及手改角色文档。
- [x] 实现作用域内试用凭据、稳定版本与角色文档的关联；更新自然语言工作流程和命令参考。

### Task 3: 验收

- [x] 全量 unittest、隔离项目试用、公开市场与 GitHub 来源验证、独立评审。

## 验收记录

36 项测试通过。临时 Codex 会话中，“销售”仅凭角色卡已有的报价复核方法算出 3 × 25 = 75 元，并指出报价多了 1 元，项目中没有生成技能搜索或下载记录。

公共市场实测从 skills.sh 找到 obra/superpowers 的 test-driven-development，获取到 MIT 许可的固定提交 `22f0b463e7a5e579904dd6211a520321035526f7`。另一个隔离测试让报价复核脚本实际处理合成输入并生成输出，核对无误才写入角色卡。

独立评审后的回归覆盖全局角色卡的跨项目链接、试用输入缺失或被改写、候选改名、包中系统文件、混合许可声明与单条试用证据损坏。
