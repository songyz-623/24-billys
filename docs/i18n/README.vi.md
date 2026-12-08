<div align="center">

# 24 Billys

**Biến mọi AI Coding Agent thành một đội ngũ chuyên gia tự tiến hóa với ngữ cảnh tách biệt hoàn toàn — không máy chủ ngoài, không thư viện phụ thuộc, không tốn thêm API key.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/Phụ%20thuộc-Không%20(Stdlib%20%2B%20SQLite)-2ea44f.svg)](#vì-sao-chọn-24-billys)
[![Tests: 56 Passing](https://img.shields.io/badge/Kiểm%20thử-56%20đạt-2ea44f.svg)](#tương-thích-và-kiểm-thử)
[![Agents](https://img.shields.io/badge/Hỗ%20trợ-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](../compatibility.md)

[English](../../README.md) | [简体中文](./README.zh-CN.md) | [繁體中文](./README.zh-TW.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Español](./README.es.md) | [Türkçe](./README.tr.md) | [Русский](./README.ru.md) | **Tiếng Việt**

</div>

---

Lấy cảm hứng từ *24 nhân cách của Billy Milligan*, **24 Billys** trang bị cho mỗi dự án một nhân cách điều phối mặc định — **Billy**. Khi công việc thực tế phát sinh, Billy sẽ linh hoạt "tách" thêm các chuyên gia phù hợp (Designer, PM, Architect, Backend, QA, Sales/Growth, Security Auditor hoặc bất kỳ chức danh tùy chỉnh nào), đưa từng chuyên gia vào **"Vùng Sáng" (ngữ cảnh Subagent tách biệt)** và điều phối qua **phiếu bàn giao cấu trúc (handoff), bộ nhớ tóm tắt SQLite và kỹ năng (skill) tự sinh**.

---

## Cài đặt & Cập nhật trong 30 giây

**Yêu cầu:** macOS / Linux / Windows với **Python 3.9+** (không `pip install`, không Docker, không MCP server, không cần thêm LLM API key).

```sh
# Cài đặt 1 dòng cho mọi công cụ Agent phổ biến (Antigravity / Claude Code / Codex / OpenCode / Cursor / Trae / Kimi / Hermes)
npx skills add songyz-623/24-billys

# Cập nhật an toàn (giữ nguyên toàn bộ vai trò, ký ức và bàn giao trong .billy/)
npx skills update 24-billys -p      # phạm vi dự án
npx skills update 24-billys -g      # phạm vi toàn cục

# Plugin Marketplace (mở khóa Session Hooks tự động)
claude plugin marketplace add songyz-623/24-billys && claude plugin install 24-billys
codex plugin marketplace add songyz-623/24-billys && codex plugin add 24-billys@billy-local

# Cài đặt quy tắc thường trực & CLI độc lập (~/.local/bin/billy)
python3 install.py --project "/path/to/your-project" --agents all
python3 install.py --global-hosts all --install-cli
```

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

## Danh sách Lệnh Đầy đủ

Mọi lệnh đều hỗ trợ `--json` và chấp nhận tên vai trò hoặc ID (`role_...`). Chi tiết giao thức JSON: [commands.md](../../skills/24-billys/references/commands.md).

* **Luồng làm việc chính**: `billy init`, `billy status`, `billy config`, `billy route --task "..."`, `billy brief <vai_trò> --task "..."`, `billy finish <vai_trò> --task "..." --outcome "..." [--to ...] [--deliverable ...] [--risk ...] [--remember ...] [--sid ...]`, `billy dashboard --out-html .billy/dashboard.html`, `billy migrate-v1`
* **Quản lý vai trò (`persona`)**: `list` / `show` / `create` / `edit` / `personality` / `rename` / `learn` / `sleep` / `wake` / `merge` / `delete-preview` / `delete` / `export` / `import`
* **Bộ nhớ tóm tắt (`memory`)**: `add` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **Bàn giao, Kỹ năng & Phiên làm việc**: `handoff list|show|create|accept|done|cancel`, `skill scan|search|acquire|bind|unbind|draft|drafts|promote`, `session skip|show|joint`

---

## Tương thích và Kiểm thử

Xem bảng tương thích đầy đủ tại [docs/compatibility.md](../compatibility.md). Chạy toàn bộ 56 bài kiểm thử tự động:
```sh
python3 -m unittest discover -s tests -v
```

Nếu **24 Billys** giúp quy trình code AI của bạn sắc bén hơn, hãy tặng repo một **Star** ⭐ nhé! Giấy phép: [MIT](../../LICENSE).
