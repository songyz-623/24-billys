<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys Banner" width="100%" />

# 24 Billys

**Biến mọi AI Coding Agent thành một đội ngũ chuyên gia tự tiến hóa với ngữ cảnh tách biệt hoàn toàn — không máy chủ ngoài, không thư viện phụ thuộc, không tốn thêm API key.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/Phụ%20thuộc-Không%20(Stdlib%20%2B%20SQLite)-2ea44f.svg)](#vì-sao-chọn-24-billys)
[![Tests: 72 Passing](https://img.shields.io/badge/Kiểm%20thử-72%20đạt-2ea44f.svg)](#tương-thích-và-kiểm-thử)
[![Agents](https://img.shields.io/badge/Hỗ%20trợ-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](../compatibility.md)

[English](../../README.md) | [简体中文](./README.zh-CN.md) | [繁體中文](./README.zh-TW.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Español](./README.es.md) | [Türkçe](./README.tr.md) | [Русский](./README.ru.md) | **Tiếng Việt**

</div>

---

Lấy cảm hứng từ *24 nhân cách của Billy Milligan*, **24 Billys** trang bị cho mỗi dự án một nhân cách điều phối mặc định — **Billy**. Khi công việc thực tế phát sinh, Billy sẽ linh hoạt "tách" thêm các chuyên gia phù hợp (Designer, PM, Architect, Frontend, Backend, QA, Sales/Growth, Security Auditor hoặc bất kỳ chức danh tùy chỉnh nào), đưa từng chuyên gia vào **"Vùng Sáng" (ngữ cảnh Subagent tách biệt)** và điều phối qua **phiếu bàn giao cấu trúc (handoff), bộ nhớ tóm tắt SQLite và kỹ năng (skill) tự sinh**.

> **Đừng nhồi nhét thẩm mỹ UI, migration cơ sở dữ liệu, checklist QA và nội dung marketing vào chung một khung chat ngày càng nhiễu loạn nữa.**
> Một dự án. Một đội ngũ biết tự trưởng thành. Ngữ cảnh sạch cho mọi chuyên gia. Dùng chung xuyên suốt mọi AI Coding Agent phổ biến.


---

## Trình trực quan hóa Spotlight trực tiếp (`billy ui`)

Chỉ dùng thư viện chuẩn Python (không npm, không React, không CDN): theo dõi The Spot, luồng bàn giao và bộ nhớ cô lập RBAC theo thời gian thực.

<p align="center">
  <img src="../../assets/spotlight-demo.gif" alt="24 Billys Live Spotlight Visualizer" width="100%" />
</p>

```sh
./billy ui --demo   # Interactive multi-host walkthrough (isolated sandbox)
billy ui            # Single-port multi-project Hub (http://127.0.0.1:9871/<project>)
billy ui --stop     # Stop the background Spotlight UI Hub
```

---

## Cài đặt & Cập nhật trong 30 giây

**Yêu cầu:** macOS / Linux / Windows với **Python 3.9+** (không `pip install`, không Docker, không MCP server, không cần thêm LLM API key).

### 1. Skill Đa nền tảng (Khuyên dùng — 1 dòng cho mọi Agent)
```sh
# Cài vào dự án hiện tại (thêm -g để cài toàn cục)
npx skills add songyz-623/24-billys

# Xem danh sách skill trước khi cài
npx skills add songyz-623/24-billys --list

# Cập nhật an toàn (giữ nguyên toàn bộ vai trò, ký ức và bàn giao trong .billy/!)
npx skills update 24-billys -p      # phạm vi dự án
npx skills update 24-billys -g      # phạm vi toàn cục

# Gỡ cài đặt
npx skills remove 24-billys
```

### 2. Plugin Marketplace (Mở khóa Session Hooks tự động)
```sh
# Claude Code
claude plugin marketplace add songyz-623/24-billys && claude plugin install 24-billys && claude plugin update 24-billys

# OpenAI Codex
codex plugin marketplace add songyz-623/24-billys && codex plugin add 24-billys@billy-local
```

### 3. Trình cài đặt Dự án & CLI Độc lập (`install.py`)
```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys

python3 install.py --project "/path/to/your-project" --agents all
python3 install.py --global-hosts all --install-cli
```

---

## Cơ chế Hoạt động (Kiến trúc "Vùng Sáng / The Spot")

```mermaid
flowchart TD
    U[Yêu cầu của bạn] --> B["Billy (Bộ điều phối phiên chính / Người gác cổng)"]
    B -->|"1. billy route"| CLI["billy CLI (Engine nội bộ không phụ thuộc)"]
    CLI <--> DB[(".billy/billy.db\nSQLite WAL + FTS5")]
    CLI <--> CARDS[".billy/roles/*.md & .billy/skills/"]
    B -->|"Việc nhỏ gọn"| DIRECT[Billy tự xử lý trực tiếp]
    B -->|"Việc chuyên sâu: billy brief"| SUB["Subagent Mới Tách Biệt ('Vùng Sáng')\nHồ sơ vai trò + Ranh giới + Skill riêng\n+ Ký ức liên quan + Phiếu Handoff đầu vào"]
    SUB -->|"Chạy song song hoặc nối tiếp"| OUT[Thiết kế / Prototype / Mã nguồn / Kiểm thử / Kế hoạch GTM]
    SUB -->|"3. billy finish"| CLI
    CLI -->|"Lưu nguyên tử Handoff + Ký ức tóm tắt + Session ID"| DB
    SUB -->|"Trả kết quả tinh gọn"| B
    B -->|"Tổng hợp báo cáo / bàn giao chặng tiếp"| U
```

### Ví dụ Thực tế
1. Bạn yêu cầu: *"Làm một ứng dụng lịch nhắc việc — cho tôi thiết kế gọn gàng và prototype tương tác."*
2. **Billy** chạy `route`, đề xuất tách vai trò **Designer** (đủ bối cảnh, năng lực, ranh giới `Do`/`Don't` và gu thẩm mỹ) rồi điều phối chạy trong Subagent tách biệt.
3. Giữa chừng bạn bổ sung: *"Thêm ngay một thiên tài Sales/Growth để hiểu sản phẩm từ ngày đầu."*
4. **Billy** lập tức tách vai trò **Sales**, chuẩn bị **hai bản Brief Vùng Sáng song song** cho **Designer** và **Sales** chạy đồng thời trong hai ngữ cảnh tách biệt — Designer tập trung tối đa vào UX không bị nhiễu bởi lời quảng cáo; Sales đọc tài liệu thiết kế để đề xuất định vị và chiến lược tăng trưởng ban đầu mà không vướng chi tiết CSS.
5. Mỗi vai trò kết thúc bằng `billy finish`, lưu **Phiếu Handoff có cấu trúc**, **ký ức tóm tắt** và **ID phiên trò chuyện thật của công cụ chủ**.

---

## Vì sao chọn 24 Billys?

| Tính năng | Bộ Prompt tĩnh / Một Agent duy nhất | **24 Billys (v2)** |
| :--- | :--- | :--- |
| **Hình thành đội ngũ** | Nhồi sẵn 15 vai trò cố định từ ngày đầu | Bắt đầu từ **Billy**, đề xuất & tách chuyên gia theo đúng nhu cầu dự án (`ask` / `auto`) |
| **Cách ly ngữ cảnh** | UI, DB, QA và marketing trộn lẫn gây nhiễu | **Cách ly cứng bằng Subagent** + `brief` kiểm soát ngân sách token + **Phiếu Handoff** |
| **Bộ nhớ thông minh** | Lưu toàn bộ lịch sử chat hoặc Markdown phẳng | Một tệp **SQLite (WAL + FTS5)**: lưu tóm tắt tinh gọn + con trỏ `session_id` + tìm kiếm đa từ khóa có trọng số |
| **Quyền riêng tư & Dọn dẹp** | Không phân quyền; quy tắc cũ gây nhiễu | RBAC 3 cấp (`private`/`shared`/`public`) + `BILLY_READER` + chuỗi `supersede` + `consolidate` + hoàn tác `session skip` |
| **Tiến hóa tính cách** | Câu cửa miệng rập khuôn | **Tiến hóa có bằng chứng**: ghi nhận bất đồng thực tế (`decisions`) và rèn gu làm việc qua `role.reflect` |
| **Hệ sinh thái Skill** | Sao chép thủ công | **Quét đa nền tảng** + xác minh giấy phép OSS & SHA256 + thử nghiệm 2 chế độ + **tự sinh skill dự án (`draft` → `promote`)** |
| **Đồng bộ đa IDE** | Mỗi công cụ một ốc đảo | **Dùng chung một đội `.billy/`** giữa Antigravity, Claude Code, Codex, Cursor, Trae, OpenCode, Kimi, Hermes và CLI |
| **Chi phí hạ tầng** | Cần MCP / Docker / Vector DB | **Bằng không.** Thuần thư viện chuẩn Python 3.9+ và 1 tệp `.db`. |

---

## Điểm Nổi bật

* **Hồ sơ Markdown dễ đọc + SQLite bền bỉ**: Vai trò lưu dưới dạng `.billy/roles/<Vai_trò>.md` chỉnh sửa trực tiếp; ký ức, handoff và nhật ký phiên quản lý trong `.billy/billy.db` (WAL + FTS5).
* **Bộ não chung xuyên suốt mọi IDE**: Chuyển đổi tự do giữa Antigravity, Claude Code, Codex, Cursor, Trae, OpenCode, Kimi, Hermes và CLI trên cùng dự án mà không mất ngữ cảnh.
* **Bộ lọc tên chức danh**: Ngăn LLM tạo vai trò rác theo tên tác vụ dùng một lần; hỗ trợ đổi tên giữ nguyên ID.
* **Hợp nhất & Mang chuyên gia sang dự án mới**: `persona merge` gộp vai trò trùng lặp không mất dữ liệu; `persona export/import` chỉ mang theo ký ức sở thích `portable` (tuyệt đối không rò rỉ bí mật dự án).
* **Tự sinh Skill dự án & Bảng điều khiển HTML**: `skill draft` → `skill promote` và `billy dashboard --out-html .billy/dashboard.html`.
* **Di trú tự động từ v1 không mất dữ liệu**: `init` và `install.py` tự động nhập dữ liệu v1 cũ.

---

## Danh sách Lệnh Đầy đủ

Mọi lệnh đều hỗ trợ `--json` và chấp nhận tên vai trò hoặc ID (`role_...`). Chi tiết giao thức JSON: [commands.md](../../skills/24-billys/references/commands.md).

### Luồng Làm việc Chính
| Lệnh | Mô tả |
| :--- | :--- |
| `billy init [--mode project\|global] [--split-mode ask\|auto] [--style pragmatic\|balanced\|immersive] [--no-migrate]` | Khởi tạo `.billy/` (tự di trú dữ liệu v1) |
| `billy status` / `billy config [...]` | Xem trạng thái đội ngũ / cập nhật cấu hình |
| `billy route --task "<tác_vụ>"` | Định tuyến cục bộ không tốn LLM và gợi ý tách vai trò |
| `billy brief <vai_trò> --task "<tác_vụ>" [--handoff <id>] [--budget 2500]` | Lắp ráp bản Brief 6 phần sạch sẽ cho Subagent |
| `billy finish <vai_trò> --task "..." --outcome "..." [--to ...] [--deliverable ...] [--decision ...] [--risk ...] [--next-action ...] [--remember ...] [--remember-shared ...] [--learn ...] [--complete-handoff <id>] [--sid ...] [--turn ...]` | Kết thúc nguyên tử: ghi handoff, ký ức tóm tắt và ID phiên |
| `billy dashboard [--out-md <path>] [--out-html <path>]` / `billy migrate-v1` | Xuất bảng tổng quan đội ngũ / di trú v1 thủ công |

<details>
<summary><strong>Quản lý Vai trò (<code>billy persona ...</code> — 13 lệnh)</strong></summary>

* `list` / `show <vai_trò>` / `create <nghề_nghiệp> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]`
* `edit <vai_trò> [...]` / `personality <vai_trò> "..."` / `rename <vai_trò> <tên_mới>` / `learn <vai_trò> "<phương_pháp>"`
* `sleep <vai_trò>` / `wake <vai_trò>` / `merge <nguồn> <đích>` / `delete-preview <vai_trò>` / `delete <vai_trò> [--keep-shared id]`
* `export <vai_trò> [--dest ...]` / `import <tên_hoặc_đường_dẫn> [--as ...]`

</details>

<details>
<summary><strong>Bộ nhớ, Bàn giao, Kỹ năng & Phiên làm việc (26 lệnh)</strong></summary>

* **Bộ nhớ (`memory`)**: `add` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **Bàn giao (`handoff`)**: `list` / `show` / `create` / `accept` / `done` / `cancel`
* **Kỹ năng (`skill`)**: `scan` / `search` / `acquire` / `bind` / `unbind` / `draft` / `drafts` / `promote`
* **Phiên làm việc (`session`)**: `skip <sid> <turn>` / `show <sid>` / `joint <vai_trò_1> <vai_trò_2>`

</details>

---

## Cấu trúc Thư mục Dự án (`.billy/`)

```text
.billy/
├── billy.db                 # Cơ sở dữ liệu SQLite hợp nhất (WAL + FTS5)
├── config.json              # Cấu hình dự án
├── roles/                   # Hồ sơ vai trò Markdown có thể sửa trực tiếp
├── skills/                  # Skill dự án tự sinh (_drafts/ chứa bản nháp)
├── skill-data/              # Bản chụp SHA256 của skill bên ngoài và kết quả thử nghiệm
└── runtime/                 # Runtime cục bộ không phụ thuộc do install.py cài đặt
```

---

## Tương thích và Kiểm thử

Xem bảng tương thích đầy đủ tại [docs/compatibility.md](../compatibility.md). Chạy toàn bộ 56 bài kiểm thử tự động:
```sh
python3 -m unittest discover -s tests -v
```

Nếu **24 Billys** giúp quy trình code AI của bạn sắc bén hơn, hãy tặng repo một **Star** ⭐ nhé! Giấy phép: [MIT](../../LICENSE).

---

## Cộng đồng

* **Tham gia Discord**: [![Join Discord](https://img.shields.io/badge/Discord-Tham%20gia-5865F2?logo=discord&logoColor=white)](https://discord.gg/X2KjFsBKq)
