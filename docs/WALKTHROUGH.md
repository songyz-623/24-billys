# 昨天那个按钮，再蓝一点

这次演示用本地 CLI 模拟宿主切换。用临时项目和合成标识，既不启动第三方 Agent，也不会实际把日期推到明天。直接运行自动化版本可以检查每一步的结果。

```sh
python3 -B -m unittest discover -s tests -p test_release_flow.py -v
```

## 1. 接手一个已有的 React 项目

从仓库根目录打开一个新的终端，在同一个终端依次执行。下面的函数只在当前终端生效。输出使用 JSON，方便核对任务 ID。真实工作中由 Agent 传递这些字段。

```sh
BILLY="$PWD/billy"
DEMO=$(mktemp -d)
mkdir -p "$DEMO/shop/src"
cd "$DEMO/shop"
printf '%s\n' '{"dependencies":{"react":"^18"}}' > package.json
printf '%s\n' 'export const Pay = () => <button>Pay</button>' > src/Pay.tsx
billy_demo() {
  HOME="$DEMO" BILLY_HOME="$DEMO/data" BILLY_SID="" CODEX_THREAD_ID="" CLAUDE_SESSION_ID="" CLAUDE_CODE_SESSION_ID="" python3 "$BILLY" --json "$@"
}
billy_demo init --lang zh-CN
billy_demo scan --apply --only 前端
billy_demo status
```

检查 `onboarding.mode` 为 `existing_project`。先看 React 和目录证据，再选择前端。此时有比利和前端。重复 init 不会覆盖已有团队。

## 2. 从一个宿主交付，留下一张给比利的交接

```sh
RUN=$(billy_demo --host claude-code brief 前端 --task 实现支付按钮 --sid demo-a |
  python3 -c 'import json,sys; print(json.load(sys.stdin)["execution_id"])')
billy_demo --host claude-code finish 前端 --task 实现支付按钮 --sid demo-a \
  --execution-id "$RUN" --outcome 支付按钮已添加 --deliverable src/Pay.tsx \
  --decision 保留原文案 --to 比利 --next-action 复核交付
```

这一步记录已有文件，未运行浏览器检查，验证为 unverified。交付为 delivered，反馈为 unknown。未收到回复不需要反复追问。

## 3. 换一个工具接着改

```sh
billy_demo --host codex resume
PREVIOUS=$(billy_demo --host codex route --task 昨天那个按钮，再蓝一点 --sid demo-b |
  python3 -c 'import json,sys; print(json.load(sys.stdin)["recommendation"]["related_id"])')
billy_demo --host codex brief 前端 --task 再蓝一点 --mode light --sid demo-b \
  --kind change --related-id "$PREVIOUS"
billy_demo --host codex task show "$PREVIOUS"
```

新简报包含 `src/Pay.tsx` 和“保留原文案”。两次任务共享 context_id，task_id 不同。最初的交付仍然关闭，交给比利的复核单保持开放。演示在新任务开工时结束。可以运行以下命令查看临时团队，再停止服务。

```sh
billy_demo ui
billy_demo ui --stop
```

## 安装方式

- 项目规则和运行时用 `python3 install.py --project /path/to/project --agents codex claude-code`。替换成[目标宿主](compatibility.md)。升级前请看[迁移说明](DATA.md)。
- 独立 Skill 复制整个 `skills/24-billys/`。也可用 `npx skills add songyz-623/24-billys` 从远端安装。该方式使用外部软件和远端默认分支，未发布版本请从本地检出验证。
- 独立启动器用 `python3 install.py --install-cli`，默认写到 `~/.local/bin`，依赖此仓库中的脚本路径。全局 Skill 可用 `--global-hosts codex` 等实际支持的宿主参数。升级后运行 `doctor` 查冲突。
- 插件包入口见 [Claude Code](../.claude-plugin/marketplace.json) 和 [Codex](../.agents/plugins/marketplace.json)。命令或插件安装成功并不能证明已触发 Hook。
