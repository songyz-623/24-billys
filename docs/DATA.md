# 数据、迁移与退出

适用于 24 Billys 3.0.0 和 SQLite 库格式 3。**`billy backup` 只备份数据库。** 若要更换电脑、回退整套运行时或清除项目，请另存项目文件、角色卡、配置、技能和规则，先在新位置核验。

## 数据在哪里

| 位置 | 内容 | SQLite 快照包含 |
|---|---|---|
| `.billy/billy.db` | 记忆与授权、来源索引、交接、任务、执行、事件、活动状态及检索索引 | 是，包括已提交的 WAL 事务 |
| `.billy/roles/*.md`、`.billy/config.json` | 角色卡与偏好设置，配置格式号独立于数据库版本 | 否 |
| `.billy/skills/`、`.billy/skill-data/` | 项目技能、草稿、候选包与试验记录 | 否 |
| `.billy/backups/` | 每次迁移、手动备份、恢复前保存的数据库副本 | 否 |
| `.billy/runtime/`、项目指令与 Skill 入口 | 安装器部署的运行时和宿主绑定 | 否 |
| `~/.billy/` 或 `BILLY_HOME` | 项目注册表 `scopes.json`、携带库 `library/`、全局数据 `global/` | 只包括当前作用域使用的数据库 |
| 宿主自有目录 | 原始对话、宿主配置与原生会话索引 | 否 |

项目模式优先使用项目自己的 `.billy/`。全局模式使用 `~/.billy/global/` 下的数据库与团队，项目记录按根路径隔离。**全局模式下备份和恢复会覆盖该库中的所有项目。** 本地文件是明文。角色读取权限约束 Billy 的召回范围，拥有本机文件访问权的人仍可查看数据库、快照和离线看板。初始化会追加数据库、日志、锁和备份目录的 Git 忽略规则。已纳入版本控制的文件不会自动移除。分享角色卡、配置、看板或导出包前请复核内容。

默认持久化工作摘要和来源指针。不要把凭据、个人资料或对话全文填入任务、交接、记忆或命令参数。扫描可列出当前项目已知的会话 ID 和本地索引元数据。历史内容预览需要选择宿主、会话和同意标记。实时会话查看器可按需读取本地原文，限制见[宿主矩阵](compatibility.md)。

## 升级前后

停止正在运行的工作和看板。以下命令在新版源码目录运行。将 `PROJECT` 换成目标项目绝对路径。首次安装且没有旧库时可直接运行安装器。

```sh
PROJECT="/path/to/project"
CLI="skills/24-billys/scripts/billy_cli.py"
python3 "$CLI" --version
python3 "$CLI" --project "$PROJECT" doctor
python3 "$CLI" --project "$PROJECT" preflight
python3 "$CLI" --project "$PROJECT" backup
```

1. `preflight` 和 `doctor` 不触发迁移。核对 `path`、`version`、`target_version`、`supported`、`integrity` 和 `backups`。若已有库且 `integrity` 不是 `ok`，先保全原文件并排查。若 `supported` 为假，换用兼容的新版入口。
2. 记下 `backup` 返回的 `path`，将快照和同一时间点的非数据库文件另存到项目之外。不要直接复制运行中的 `billy.db`，最近的事务可能只存在于 WAL。
3. 对原先安装的宿主重新运行安装器。下例选择 Codex 和 Claude Code。仅用独立脚本的项目也可直接执行新版 `status` 触发升级。

```sh
python3 install.py --project "$PROJECT" --agents codex claude-code
python3 "$CLI" --project "$PROJECT" status --json
python3 "$CLI" --project "$PROJECT" preflight
python3 "$CLI" --project "$PROJECT" resume --json
```

旧库第一次进入新版运行时会自动备份。建表、来源补录、路径更新和库版本变更在一个 SQLite 事务内完成。旧角色 ID、授权、交接和来源保留，缺少证据的记录不补造历史任务。重复打开已升级的库不会重复迁移。更早的 v1 主机分库可用 `billy migrate-v1` 导入，保留原始目录。`init --no-migrate` 只跳过 v1 导入。

若出现 `unsupported_database_version`，检查 `billy --version` 与 `billy doctor` 列出的入口。更新项目运行时、全局 Skill、命令行启动器和插件，关闭旧进程后再试。不应手动调低库版本号。

## Codex

Codex CLI 0.174.0 实测。先停旧看板和写入进程，保存完整项目数据、旧插件来源和版本。全局模式另存全局目录。用 `codex plugin marketplace list` 确认 `billy-local` 属于本项目。首次安装跳过删除步骤。已经跟踪 GitHub 的 `main` 分支时直接执行更新。

从本地目录或固定标签切换来源时，先确认旧来源可恢复。以下第一条命令移除同名市场的注册，Git 来源的本地检出也会被删除。不要在该检出中存放自己的项目或未提交的修改。

```sh
codex plugin marketplace remove billy-local
codex plugin marketplace add songyz-623/24-billys --ref main
codex plugin add 24-billys@billy-local
```

以后更新时运行以下命令。检查 `errors` 为空，已安装项的 `version` 符合预期且 `enabled` 为真。

```sh
codex plugin marketplace upgrade billy-local --json
codex plugin list -m billy-local --json
```

新开会话，用新版插件的入口执行上面的 `preflight`、`status` 和 `resume`。有项目运行时的还需按上文更新该入口。只装插件时不需要额外安装项目规则。若要回退，先按下节用新版恢复旧库并核对版本，然后恢复配套文件。将上面切换来源的 `--ref main` 换成原版标签（例如 `--ref v2.4.2`），或重新添加原本的本地目录。确认旧插件和旧库匹配再恢复工作。回退会丢失快照之后的更改，先另存当前版本。

## 恢复、移机和副本

- **恢复数据库**。将快照放回当前作用域的 `backups/` 目录，保留原来的 `billy-*.db` 文件名。传入文件名或该目录内的绝对路径。恢复前会校验快照，并在存在当前数据库时保存 `previous_backup`。恢复会替换当前库中的全部记录。若回退角色或技能修改，也需要一并恢复对应的外部文件。
- **恢复旧版**。恢复后先运行 `preflight`。要停留在旧版，请同时还原旧运行时及配套文件，使用旧入口读取。重新运行新版 `status` 或启动新版看板会再次升级数据库。

```sh
python3 "$CLI" --project "$PROJECT" restore "$SNAPSHOT"
python3 "$CLI" --project "$PROJECT" preflight
```

- **移动项目或换电脑**。记录 `status --json` 中的 `project_id`。停止写入后复制项目和完整的 `.billy/`，包括角色卡、技能与备份。若只带了快照和非数据库文件，在新位置用新版 `restore` 恢复。旧路径不可见时，运行 `status --json` 将本地记录重新关联到新路径。核对项目 ID、角色、记忆和 `resume` 结果。检查外部技能路径与宿主入口，必要时重新安装。宿主原文不会随快照迁移。
- **保留独立副本**。复制含数据库的本地项目，首次打开副本时若原路径下仍有另一份数据库，副本会生成新的 `project_id` 并记录 `forked_from`。旧路径不可见时无法自动识别异机上的独立副本。只有源代码的 Git 克隆需要重新初始化。
- **全局模式**。旧根路径与新根路径视为不同项目。没有根据同名目录自动合并或重绑的机制。迁移全局数据应保留完整的 `BILLY_HOME` 和原项目路径。跨项目只携带明确选中的角色经验时使用导出功能。

## 选择性导出和撤回

```sh
billy persona export "测试" --preview
billy persona export "测试" --include-memory "$MEMORY_ID" --dest "$BUNDLE"
billy persona import "$BUNDLE"
```

在目标项目执行最后一条命令。预览会列出可导出的 ID。未指定 `--include-memory` 时导出全部符合条件的记录，可重复传入此参数限制范围。导出包包含职业名称、模型偏好、技能名称和筛选后的通用方法或偏好。经验必须处于有效状态、明确标记为可携带、作用域为用户或角色且无过期时间。项目专属数据、任务、源对话和技能文件不随角色包传递。

用户要求本轮不记录时停止写入。已有真实轮次时，`billy --host codex session skip "$SID" "$TURN"` 可标记跳过并回滚该轮未提交的记忆修订。已登记轮次会返回 `already_recorded`。明确删除单条记忆可使用 `billy memory forget "$MEMORY_ID"`。这些操作不会擦除历史备份、独立导出文件、宿主原文或其他系统中的副本。

## 卸载与清除

```sh
python3 install.py --project "$PROJECT" --uninstall
```

默认卸载移除项目运行时、受管规则和 Skill 入口。共享指令文件保留标记块之外的项目规则，角色、数据库、配置和快照留在 `.billy/`。重新安装后可以继续使用。全局 Skill 和 CLI 启动器需单独用对应的 `--global-hosts` 或 `--install-cli` 配合 `--uninstall` 移除。

**彻底清除项目**时，先确认外部备份可用，再在项目卸载命令末尾添加 `--purge-data`。它会删除整个项目 `.billy/`，包括其中的备份、个人文件和旧版分库。项目外保存的导出、快照、全局仓库与宿主对话仍需分别处理。

## 复现验证

在完整源码仓库中运行下列命令。测试只操作临时项目与临时 HOME。

```sh
python3 -B -m unittest discover -s tests -p test_storage_v3.py -v
python3 -B -m unittest discover -s tests -p test_portability_v3.py -v
```

2026-12-29 实测了 v2.4.2 安装、写入、升级、旧版写入被拒、恢复后由旧版读取。还用空白 HOME 和变更后的路径模拟换电脑，验证跨宿主续做、卸载与重装。测试需要本地 `v2.4.2` 标签才能运行真实旧版演练，缺标签时该项标为跳过。跨操作系统搬迁和真实第三方宿主仍待验证。
