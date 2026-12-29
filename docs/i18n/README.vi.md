<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys" width="100%" />

# 24 Billys

**Switch your AI. Keep your team.**

[![CI](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml/badge.svg)](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)

[English](../../README.md) · [简体中文](../../docs/i18n/README.zh-CN.md) · [繁體中文](../../docs/i18n/README.zh-TW.md) · [日本語](../../docs/i18n/README.ja.md) · [한국어](../../docs/i18n/README.ko.md) · [Español](../../docs/i18n/README.es.md) · [Türkçe](../../docs/i18n/README.tr.md) · [Русский](../../docs/i18n/README.ru.md) · **Tiếng Việt**

</div>

24 Billys lưu nhóm AI của dự án trên máy bằng Markdown và SQLite. Khi đổi công cụ lập trình, bạn vẫn tìm được người phụ trách, tệp, quyết định và công việc còn lại.

> Hôm qua lập trình viên giao diện đã hoàn tất trang thanh toán. Hôm nay bạn mở lại dự án bằng trình soạn thảo khác và nói “Cho nút đó xanh hơn một chút”.

Billy tìm lại người phụ trách và tệp rồi liên kết thay đổi với lần bàn giao trước. Khi chưa có lịch sử, Billy có thể tự sửa việc nhỏ. Nếu bạn im lặng, đánh giá vẫn chưa xác định.

[Skill](#skill) · [Quy tắc dự án](#project) · [CLI](#terminal) · [Tiện ích gốc](#plugins) · [Cập nhật và gỡ cài đặt](#upgrade) · [Sân khấu pixel](#stage) · [Tra cứu lệnh](#commands)

[Claude Code](#project) · [Cursor](#project) · [Gemini CLI](#project) · [GitHub Copilot](#project) · [Google Antigravity](#project) · [Hermes Agent](#project) · [Kimi Code CLI](#project) · [OpenAI Codex](#project) · [OpenCode](#project) · [Trae](#project) · [CLI](#terminal)

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

<a id="start"></a>

## Chọn cách bắt đầu

Chỉ cần chọn một cách. Dùng Skill để gọi Billy khi cần, hoặc cài quy tắc dự án để công cụ đọc hướng dẫn cộng tác. Bạn cũng có thể dùng riêng dòng lệnh.

**macOS · Linux · Windows** · Python 3.9+ · SQLite

**Trước khi nâng cấp, hãy dừng phiên bản cũ và sao lưu toàn bộ thư mục `.billy/`. Bản sao tự động chỉ chứa SQLite. Phiên bản cũ không thể ghi vào cơ sở dữ liệu mới.** [↗](../../docs/DATA.md)

<a id="skill"></a>

### Agent Skills

Nếu có Node.js, chạy lệnh sau trong dự án đích và chọn công cụ. Để cài thủ công, sao chép toàn bộ thư mục [skills/24-billys/](../../skills/24-billys/) vào thư mục kỹ năng của công cụ.

```sh
npx skills add songyz-623/24-billys --list
npx skills add songyz-623/24-billys --skill 24-billys
```

Thêm `-g` để cài đặt toàn cục.

<a id="project"></a>

### Quy tắc dự án

Chạy trình cài đặt từ kho mã này. Thay `all` bằng một hoặc nhiều tên trong bảng, cách nhau bằng dấu cách. Đường dẫn tính từ thư mục gốc của dự án đích.

```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys
python3 install.py --project "/path/to/your-project" --agents all
```

| Công cụ | install.py | Tệp quy tắc dự án | Skill / CLI |
| --- | --- | --- | --- |
| Claude Code | `--agents claude-code` | `CLAUDE.md` | `.claude/skills` |
| Cursor | `--agents cursor` | `AGENTS.md` / `.cursor/rules/24-billys.mdc` | `.agents/skills` |
| Gemini CLI | `--agents gemini` | `GEMINI.md` | `.agents/skills` |
| GitHub Copilot | `--agents copilot` | `.github/copilot-instructions.md` | `.agents/skills` |
| Google Antigravity | `--agents antigravity` | `AGENTS.md` | `.agents/skills` |
| Hermes Agent | `--agents hermes` | `AGENTS.md` | `.agents/skills` |
| Kimi Code CLI | `--agents kimi` | `AGENTS.md` | `.kimi/skills` |
| OpenAI Codex | `--agents codex` | `AGENTS.md` | `.agents/skills` |
| OpenCode | `--agents opencode` | `AGENTS.md` | `.agents/skills` |
| Trae | `--agents trae` | `.trae/rules/24-billys.md` | `.trae/skills` |
| CLI | `--agents cli` | — | `.billy/runtime/scripts/billy_cli.py` |

[compatibility.md](../compatibility.md) · [SKILL.md](../../skills/24-billys/SKILL.md) · [install.py](../../install.py)

Chạy ví dụ từ thư mục mã nguồn. Liệt kê nhiều công cụ sau một tùy chọn `--agents`.

```sh
python3 install.py --project "/path/to/your-project" --agents cursor gemini opencode
```

<a id="terminal"></a>

### CLI · Thử bản demo

Dùng Python 3.9 trở lên có SQLite. Chạy bản demo từ kho này, nhấn Ctrl+C để dừng rồi chuyển sang dự án của bạn. Phần lõi không cần gói bên ngoài, tài khoản hay khóa API bổ sung.

```sh
python3 billy ui --demo
```

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang vi &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

<details>
<summary><strong>Skill toàn cục và trình chạy CLI</strong></summary>

Dùng `--global-hosts` cho công cụ có thư mục kỹ năng toàn cục. Trình chạy trỏ tới kho mã này. Hãy giữ nguyên kho mã và thêm `~/.local/bin` vào PATH.

```sh
python3 install.py --install-cli
```

```sh
python3 install.py --global-hosts all
```

</details>

<a id="plugins"></a>

### Tiện ích gốc

Chọn kho tiện ích của công cụ. Khởi động lại rồi chạy `billy doctor` trong phiên mới để kiểm tra xem đã nhận được sự kiện Hook chưa.

| Công cụ | Cài đặt | Cập nhật |
| --- | --- | --- |
| [Claude Code](../../.claude-plugin/marketplace.json)<br>[24-billys](../../.claude-plugin/plugin.json) | `claude plugin marketplace add songyz-623/24-billys`<br>`claude plugin install 24-billys@24-billys` | `claude plugin marketplace update 24-billys`<br>`claude plugin update 24-billys@24-billys` |
| [OpenAI Codex](../../.agents/plugins/marketplace.json)<br>[billy-local](../DATA.md#codex) | `codex plugin marketplace add songyz-623/24-billys --ref main`<br>`codex plugin add 24-billys@billy-local` | `codex plugin marketplace upgrade billy-local`<br>`codex plugin list -m billy-local --json` |

<a id="upgrade"></a>

### Cập nhật và gỡ cài đặt

Nếu dùng `install.py`, hãy cập nhật kho mã rồi chạy lại lệnh cài đặt ban đầu. Gỡ quy tắc vẫn giữ dữ liệu nhóm. Để cập nhật Skill toàn cục, thay `-p` bằng `-g`.

Chạy `billy doctor` trong phiên mới. Để quay lại, hãy khôi phục cả tiện ích cũ và dữ liệu trước khi cập nhật.

| Công cụ | Cập nhật | Gỡ cài đặt |
| --- | --- | --- |
| Agent Skills | `npx skills update 24-billys -p`<br>`npx skills update 24-billys -g` | `npx skills remove 24-billys`<br>`npx skills remove 24-billys -g` |
| Quy tắc dự án | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --project "/path/to/your-project" --uninstall` |
| Skill toàn cục và trình chạy CLI | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --global-hosts all --uninstall`<br>`python3 install.py --install-cli --uninstall` |
| Claude Code | [↑](#plugins) | `claude plugin uninstall 24-billys@24-billys --keep-data` |
| OpenAI Codex | [↑](#plugins) | `codex plugin remove 24-billys@billy-local` |

<a id="stage"></a>

## Sân khấu pixel · `billy ui`

| Sân khấu pixel | Phiên và tác nhân con |
| --- | --- |
| ![Sân khấu pixel](../../assets/spotlight-ui.png) | ![Phiên và tác nhân con](../../assets/spotlight-subagents.png) |
| Nhấp vào nhân vật để xem việc đang làm. Mở nhiệm vụ để xem bằng chứng kiểm tra, bàn giao và sao chép lệnh tiếp tục. Khi đèn tắt, nhiệm vụ vẫn có thể đang chờ duyệt. | Tìm theo công cụ, vai trò, tệp hoặc ID phiên. Có thể xem hội thoại gốc và phiên con khi xác minh được nguồn cục bộ. Tệp HTML ngoại tuyến có thể chứa ghi chú riêng tư. |

`http://127.0.0.1:9871/<project>` · `billy ui --stop` · [Spotlight](../SPOTLIGHT.md)

[Nhóm dự án](../TEAM.md) · [Thẻ vai trò](../../.billy/roles/)

<a id="workflow"></a>

## Cách Billy phân công

Tên gọi lấy cảm hứng từ *The Minds of Billy Milligan*. Khi bắt đầu chỉ có Billy. Nếu một loại công việc lặp lại, Billy có thể đề xuất chuyên gia có trách nhiệm, phương pháp và bộ nhớ riêng.

**Sau khi cài đặt, mở dự án của bạn và thử hỏi Billy**

> Xem ai đã làm trang thanh toán, đã sửa tệp nào và còn gì cần kiểm tra. Nếu cần vai trò mới, hãy đề xuất trước khi tạo.

Xem đề xuất bằng `billy scan` rồi chọn vai trò. Đổi tên không làm thay đổi ID. Trước khi xuất, hãy xem phương pháp và tùy chọn nào sẽ được chuyển sang dự án khác.

Khi làm mẫu lịch, người thiết kế nhận các ràng buộc tương tác, còn người tiếp thị nhận thông tin về người dùng và quyết định sản phẩm. Bàn giao gồm tệp mẫu, cách thông báo chưa chốt và bước tiếp theo.

```mermaid
flowchart TD
    U["Yêu cầu"] --> B["Billy · route"]
    B --> D["Sửa trực tiếp"]
    B --> O["Người phụ trách cũ"]
    B --> P["Đề xuất vai trò"]
    O --> R["brief · light / continue / isolated"]
    P --> R
    R --> F["Kiểm tra và bàn giao · finish"]
    F --> DB[(".billy/ · SQLite + Markdown")]
    DB --> C["resume"]
    C --> B
```

Tiếp tục nhiệm vụ đã tạm dừng bằng cùng ID. Liên kết thay đổi sau bàn giao với nhiệm vụ gốc. Các bước kiểm tra bắt buộc cần có bằng chứng. Bàn giao, phê duyệt và phản hồi được ghi riêng.

Quyết định có thể dành cho cá nhân (`private`), một số thành viên (`shared`) hoặc cả nhóm (`public`). Kiểm tra nguồn trước khi sửa. Có thể chuyển cách làm đã kiểm chứng thành bản nháp Skill rồi gắn cho vai trò sau khi duyệt.

## Thông tin được giữ lại

Dùng bản tóm tắt cho thay đổi nhỏ và phiên riêng khi công cụ hỗ trợ. Hồ sơ dự án được dùng chung. Khả năng mở hội thoại gốc tùy thuộc vào ứng dụng. Hãy kiểm tra ảnh chụp và thẻ vai trò trước khi chia sẻ.

<a id="commands"></a>

## Tra cứu lệnh

Trong ví dụ, `billy` là lệnh độc lập trong terminal. Nếu chỉ cài Skill hoặc tiện ích, hãy yêu cầu trợ lý chạy tập lệnh đi kèm. Khi cài vào dự án, bạn cũng có thể chạy tập lệnh cục bộ.

`billy` · `python3 /path/to/24-billys/billy` · `python3 .billy/runtime/scripts/billy_cli.py`

### Sáu lệnh thường dùng

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | Bắt đầu với Billy hoặc xem lại nhóm hiện có. |
| `billy scan` | Xem công nghệ và vai trò đề xuất trước khi áp dụng. |
| `billy status` | Kiểm tra nhóm, bộ nhớ, ứng dụng và chế độ tìm kiếm. |
| `billy resume` | Tìm lại việc còn dang dở, trở ngại, quyết định và kết quả gần đây. |
| `billy ui` | Xem vai trò, nhiệm vụ, phiên, bộ nhớ và bàn giao trên sân khấu pixel. |
| `billy doctor` | Kiểm tra đường dẫn, phiên bản và hoạt động của hook. |

`--help` · `--json` · [CLI / JSON](../../skills/24-billys/references/commands.md) · [WALKTHROUGH.md](../WALKTHROUGH.md)

<details>
<summary><strong>route · brief · finish · resume</strong></summary>

```text
billy route --task "<task>" --file <path>
billy brief <role> --task "<task>" --mode light
billy finish <role> --execution-id <execution_id> --task "<task>" --outcome "<result>" --to <next_role>
billy brief <next_role> --handoff <handoff_id> --task "<next_task>"
billy resume --task <task_id>
billy task list
billy task show <task_id>
billy task update <task_id> --criteria "<criteria>"
billy brief <role> --task-id <paused_task_id> --task "<task>"
billy brief <role> --related-id <delivered_task_id> --kind change --task "<change>"
billy abort <role> --execution-id <execution_id> --reason "<reason>"
```

</details>

<details>
<summary><strong>billy persona</strong></summary>

* `list` / `show <vai_trò>` / `create <nghề_nghiệp> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]`
* `edit <vai_trò> [...]` / `personality <vai_trò> "..."` / `rename <vai_trò> <tên_mới>` / `learn <vai_trò> "<phương_pháp>"`
* `sleep <vai_trò>` / `wake <vai_trò>` / `merge <nguồn> <đích>` / `delete-preview <vai_trò>` / `delete <vai_trò> [--keep-shared id]`
* `export <vai_trò> [--preview] [--include-memory ID] [--dest ...]` / `import <tên_hoặc_đường_dẫn> [--as ...]`

</details>

<details>
<summary><strong>billy memory · handoff · skill · session</strong></summary>

* **Bộ nhớ (`memory`)**: `add` / `explain` / `correct` / `freeze` / `adopt` / `candidates` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **Bàn giao (`handoff`)**: `list` / `show` / `create` / `accept` / `done` / `cancel`
* **Kỹ năng (`skill`)**: `scan` / `search` / `acquire` / `bind` / `unbind` / `draft` / `drafts` / `promote`
* **Phiên làm việc (`session`)**: `list` / `skip <sid> <turn>` / `show <sid>` / `joint <vai_trò_1> <vai_trò_2>`

</details>

<details>
<summary><strong>config · dashboard · backup</strong></summary>

```text
billy config --split-mode ask --budget 2500 --spotlight-timeout 30
billy scan --apply --only <role>
billy dashboard --out-md .billy/team.md --out-html .billy/dashboard.html
billy persona export <role> --preview
billy preflight
billy backup
billy restore <snapshot>
billy migrate-v1
```

</details>

## Tệp dự án

```text
.billy/
├── billy.db                 # Cơ sở dữ liệu SQLite hợp nhất (WAL + FTS5)
├── config.json              # Cấu hình dự án
├── roles/                   # Hồ sơ vai trò Markdown có thể sửa trực tiếp
├── skills/                  # Skill dự án tự sinh (_drafts/ chứa bản nháp)
├── skill-data/              # Bản chụp SHA256 của skill bên ngoài và kết quả thử nghiệm
├── backups/                 # SQLite
└── runtime/                 # Runtime cục bộ không phụ thuộc do install.py cài đặt
```

## Đo lường và giới hạn

Thử nghiệm dùng lịch sử mô phỏng. Việc nhỏ có thể cần nhiều ngữ cảnh hơn. Chi phí thực tế và tỷ lệ duy trì dài hạn vẫn chưa được đo.

<details>
<summary><strong>Chạy kiểm thử</strong></summary>

```sh
python3 -m unittest discover -s tests -v
python3 benchmarks/quality.py
```

[install.py · Công cụ](../../tests/test_portability_v3.py) · [Claude Code](../../.claude-plugin/marketplace.json) · [Codex CLI](../../tools/check_codex_upgrade.py)

</details>

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[Ví dụ](../../docs/WALKTHROUGH.md) · [Lệnh](../../skills/24-billys/references/commands.md) · [Di chuyển và quyền riêng tư](../../docs/DATA.md) · [Tương thích](../../docs/compatibility.md) · [Nghiệm thu](../../docs/ACCEPTANCE.md) · [Lộ trình](../../docs/ROADMAP.md) · [Đóng góp](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
