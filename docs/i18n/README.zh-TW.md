<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys" width="100%" />

# 24 Billys · 24個比利

**你的 AI 可以換，但你的團隊不必重來。**

**Switch your AI. Keep your team.**

[![CI](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml/badge.svg)](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)

[English](../../README.md) · [简体中文](../../docs/i18n/README.zh-CN.md) · **繁體中文** · [日本語](../../docs/i18n/README.ja.md) · [한국어](../../docs/i18n/README.ko.md) · [Español](../../docs/i18n/README.es.md) · [Türkçe](../../docs/i18n/README.tr.md) · [Русский](../../docs/i18n/README.ru.md) · [Tiếng Việt](../../docs/i18n/README.vi.md)

</div>

24 Billys 用本機 Markdown 和 SQLite 保存專案的 AI 團隊。換了開發工具，仍能找到負責人、檔案、決策和未完成的工作。

> 昨天前端工程師在 Claude Code 交付了結帳頁。今天換到 Codex，你說「那個按鈕，再藍一點。」

比利先找原負責人和檔案。修改會連回已交付的任務。在沒有相關紀錄的新專案裡，比利可直接處理。使用者沒回覆時，意見仍是未知。

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

## 在專案中試用

請準備支援 SQLite 的 Python 3.9 以上版本。可在本儲存庫啟動獨立示範，按 Ctrl+C 離開，再切到目標專案試用。核心功能無須第三方套件、帳號或額外金鑰。

```sh
python3 billy ui --demo
```

**升級前請停止舊版並完整備份 `.billy/` 目錄。自動快照只包含 SQLite，舊版不能寫入新資料庫。** [↗](../../docs/DATA.md)

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang zh-TW &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

## 六個常用指令

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | 空專案只建立比利，既有專案先檢查團隊。 |
| `billy scan` | 預覽技術與角色變動，確認後再套用。 |
| `billy status` | 檢查工具、團隊、記憶和搜尋模式。 |
| `billy resume` | 找回待辦、阻礙、決策與近期成果。 |
| `billy ui` | 查看像素舞台上的角色、任務、工作階段、記憶與交接。 |
| `billy doctor` | 檢查執行路徑、版本和 Hook 紀錄。 |

## 連接開發工具

在本儲存庫執行第一行安裝指定工具的專案規則。第二行可移除規則並保留團隊資料，也能單獨安裝 Skill。

```sh
python3 install.py --project /path/to/your-project --agents codex claude-code
```

```sh
python3 install.py --project /path/to/your-project --uninstall
```

[SKILL.md](../../skills/24-billys/SKILL.md) · [Codex](../../.codex-plugin/plugin.json) · [Claude Code](../../.claude-plugin/plugin.json) · [CLI](../../install.py)

### Codex 外掛程式

首次從 GitHub 安裝。若 `billy-local` 指向本機目錄，請先[切換來源](../DATA.md#codex)。

```sh
codex plugin marketplace add songyz-623/24-billys --ref main
codex plugin add 24-billys@billy-local
```

後續更新前，先停止舊程序並完整備份專案資料。

```sh
codex plugin marketplace upgrade billy-local
codex plugin list -m billy-local --json
```

另開工作階段執行 `billy doctor`。回復時一併還原舊版外掛程式與升級前的資料。

## 哪些內容能帶走

小改用精簡簡報。工具支援時可另開獨立工作階段。跨工具保留專案紀錄，原生對話和原文取決於工具。角色權限控制簡報內容，分享快照和角色卡前請先檢查。

## 測試與限制

基準採用模擬資料。小任務可能需要更多上下文。實際費用與長期留存仍待驗證。

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[接續工作示範](../../docs/WALKTHROUGH.md) · [指令](../../skills/24-billys/references/commands.md) · [移轉與隱私](../../docs/DATA.md) · [相容性](../../docs/compatibility.md) · [驗收報告](../../docs/ACCEPTANCE.md) · [開發規劃](../../docs/ROADMAP.md) · [參與貢獻](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
