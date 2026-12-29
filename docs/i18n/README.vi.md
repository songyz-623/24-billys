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

> Hôm qua lập trình viên giao diện đã hoàn tất trang thanh toán trong Claude Code. Hôm nay bạn mở Codex và nói “Cho nút đó xanh hơn một chút”.

Billy tìm lại người phụ trách và tệp rồi liên kết thay đổi với lần bàn giao trước. Khi chưa có lịch sử, Billy có thể tự sửa việc nhỏ. Nếu bạn im lặng, đánh giá vẫn chưa xác định.

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

## Dùng thử trong dự án

Dùng Python 3.9 trở lên có SQLite. Chạy bản demo từ kho này, nhấn Ctrl+C để dừng rồi chuyển sang dự án của bạn. Phần lõi không cần gói bên ngoài, tài khoản hay khóa API bổ sung.

```sh
python3 billy ui --demo
```

**Trước khi nâng cấp, hãy dừng phiên bản cũ và sao lưu toàn bộ thư mục `.billy/`. Bản sao tự động chỉ chứa SQLite. Phiên bản cũ không thể ghi vào cơ sở dữ liệu mới.** [↗](../../docs/DATA.md)

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang vi &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

## Sáu lệnh thường dùng

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | Bắt đầu với Billy hoặc xem lại nhóm hiện có. |
| `billy scan` | Xem công nghệ và vai trò đề xuất trước khi áp dụng. |
| `billy status` | Kiểm tra nhóm, bộ nhớ, ứng dụng và chế độ tìm kiếm. |
| `billy resume` | Tìm lại việc còn dang dở, trở ngại, quyết định và kết quả gần đây. |
| `billy ui` | Xem vai trò, nhiệm vụ, phiên, bộ nhớ và bàn giao trên sân khấu pixel. |
| `billy doctor` | Kiểm tra đường dẫn, phiên bản và hoạt động của hook. |

## Kết nối trợ lý lập trình

Từ kho này, lệnh đầu cài quy tắc dự án cho các công cụ đã chọn. Lệnh thứ hai gỡ quy tắc và giữ lại dữ liệu. Bạn cũng có thể cài riêng Skill.

```sh
python3 install.py --project /path/to/your-project --agents codex claude-code
```

```sh
python3 install.py --project /path/to/your-project --uninstall
```

[SKILL.md](../../skills/24-billys/SKILL.md) · [Codex](../../.codex-plugin/plugin.json) · [Claude Code](../../.claude-plugin/plugin.json) · [CLI](../../install.py)

### Tiện ích Codex

Cài đặt lần đầu từ GitHub. Nếu `billy-local` trỏ tới thư mục cục bộ, hãy [đổi nguồn](../DATA.md#codex) trước.

```sh
codex plugin marketplace add songyz-623/24-billys --ref main
codex plugin add 24-billys@billy-local
```

Trước mỗi lần cập nhật, hãy dừng các tiến trình cũ và sao lưu toàn bộ dữ liệu dự án.

```sh
codex plugin marketplace upgrade billy-local
codex plugin list -m billy-local --json
```

Chạy `billy doctor` trong phiên mới. Để quay lại, hãy khôi phục cả tiện ích cũ và dữ liệu trước khi cập nhật.

## Thông tin được giữ lại

Dùng bản tóm tắt cho thay đổi nhỏ và phiên riêng khi công cụ hỗ trợ. Hồ sơ dự án được dùng chung. Khả năng mở hội thoại gốc tùy thuộc vào ứng dụng. Hãy kiểm tra ảnh chụp và thẻ vai trò trước khi chia sẻ.

## Đo lường và giới hạn

Thử nghiệm dùng lịch sử mô phỏng. Việc nhỏ có thể cần nhiều ngữ cảnh hơn. Chi phí thực tế và tỷ lệ duy trì dài hạn vẫn chưa được đo.

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[Ví dụ](../../docs/WALKTHROUGH.md) · [Lệnh](../../skills/24-billys/references/commands.md) · [Di chuyển và quyền riêng tư](../../docs/DATA.md) · [Tương thích](../../docs/compatibility.md) · [Nghiệm thu](../../docs/ACCEPTANCE.md) · [Lộ trình](../../docs/ROADMAP.md) · [Đóng góp](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
