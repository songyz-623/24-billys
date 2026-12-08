<div align="center">

# 24 Billys

**Herhangi bir yapay zekâ kodlama ajanını kendi kendini geliştiren, bağlamı izole edilmiş bir uzman ekibine dönüştürün — harici sunucu yok, bağımlılık yok, ek API anahtarı yok.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/Bağımlılık-Sıfır%20(Stdlib%20%2B%20SQLite)-2ea44f.svg)](#neden-24-billys)
[![Tests: 56 Passing](https://img.shields.io/badge/Testler-56%20Başarılı-2ea44f.svg)](#uyumluluk-ve-testler)
[![Agents](https://img.shields.io/badge/Ajanlar-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](../compatibility.md)

[English](../../README.md) | [简体中文](./README.zh-CN.md) | [繁體中文](./README.zh-TW.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Español](./README.es.md) | **Türkçe** | [Русский](./README.ru.md) | [Tiếng Việt](./README.vi.md)

</div>

---

*Billy Milligan'ın 24 Kişiliği* kitabından esinlenen **24 Billys**, her projeye varsayılan bir orkestratör persona (**Billy**) kazandırır. Billy, işin gereksinimine göre uzman rolleri (Tasarımcı, Ürün Yöneticisi, Mimar, Backend, QA, Satış/Büyüme, Güvenlik Denetçisi veya özel meslekler) dinamik olarak oluşturur, her uzmanı **izole edilmiş bir Subagent bağlamında ("The Spot")** çalıştırır ve **yapılandırılmış devir teslimler (handoff), SQLite özet belleği ve kendi ürettiği yeteneklerle (skill)** ekibi yönetir.

---

## 30 Saniyede Kurulum ve Güncelleme

**Gereksinimler:** macOS / Linux / Windows ve **Python 3.9+** (`pip install`, Docker, MCP sunucusu veya ek API anahtarı gerekmez).

```sh
# Tüm büyük ajanlar için tek satırlık evrensel kurulum
npx skills add songyz-623/24-billys

# Güvenli güncelleme (.billy/ içindeki roller, bellekler ve devir teslimler korunur)
npx skills update 24-billys -p      # proje kapsamı
npx skills update 24-billys -g      # global kapsam

# Claude Code / Codex eklenti pazarları (otomatik oturum Hook'ları ile)
claude plugin marketplace add songyz-623/24-billys && claude plugin install 24-billys
codex plugin marketplace add songyz-623/24-billys && codex plugin add 24-billys@billy-local

# Kalıcı proje kuralları ve bağımsız CLI (~/.local/bin/billy) kurulumu
python3 install.py --project "/path/to/your-project" --agents all
python3 install.py --global-hosts all --install-cli
```

---

## Neden 24 Billys?

| Özellik | Statik Prompt Paketleri / Tek Ajan | **24 Billys (v2)** |
| :--- | :--- | :--- |
| **Ekip Oluşturma** | İlk günden 15 sabit rol yükler | **Billy** ile başlar; proje büyüdükçe uzman rolleri dinamik önerir/oluşturur (`ask` / `auto`) |
| **Bağlam İzolasyonu** | UI, veritabanı, QA ve pazarlama tek sohbette kirlenir | **Gerçek Subagent izolasyonu** + token bütçeli 6 parçalı `brief` + **Handoff Paketleri** |
| **Bellek Mimarisi** | Ham sohbet kayıtları veya düz Markdown | Tek dosya **SQLite (WAL + FTS5)**: damıtılmış özetler + `session_id` işaretçisi + çoklu terim ağırlıklı arama |
| **Gizlilik ve Hijyen** | Herkes her şeyi görür; eski kurallar kalır | 3 katmanlı RBAC (`private`/`shared`/`public`) + `BILLY_READER` + `supersede` zinciri + `consolidate` + `session skip` geri alma |
| **Kişilik Evrimi** | Yapay kalıp cümleler | **Kanıta dayalı gelişim**: gerçek fikir ayrılıklarını (`decisions`) kaydeder ve `role.reflect` ile muhakeme geliştirir |
| **Yetenek (Skill) Döngüsü** | Elle kopyala-yapıştır | **Çoklu ajan tarama** + açık lisans ve SHA256 doğrulama + çift modlu deneme + **kendi ürettiği proje yetenekleri (`draft` → `promote`)** |
| **Çoklu IDE Paylaşımı** | Her araçta ayrı veri | Aynı projede Antigravity, Claude Code, Codex, Cursor, Trae, OpenCode, Kimi, Hermes ve CLI arasında **tek ortak `.billy/` ekibi** |
| **Altyapı Maliyeti** | MCP / Docker / Vektör DB | **Sıfır.** Yalnızca Python 3.9+ standart kütüphanesi ve tek `.db` dosyası. |

---

## Tam Komut Referansı

Tüm komutlar `--json` destekler ve rol adı veya ID (`role_...`) kabul eder. Tam JSON şeması: [commands.md](../../skills/24-billys/references/commands.md).

* **Ana iş akışı**: `billy init`, `billy status`, `billy config`, `billy route --task "..."`, `billy brief <rol> --task "..."`, `billy finish <rol> --task "..." --outcome "..." [--to ...] [--deliverable ...] [--risk ...] [--remember ...] [--sid ...]`, `billy dashboard --out-html .billy/dashboard.html`, `billy migrate-v1`
* **Rol yönetimi (`persona`)**: `list` / `show` / `create` / `edit` / `personality` / `rename` / `learn` / `sleep` / `wake` / `merge` / `delete-preview` / `delete` / `export` / `import`
* **Özet bellek (`memory`)**: `add` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **Devir teslim, Yetenekler ve Oturumlar**: `handoff list|show|create|accept|done|cancel`, `skill scan|search|acquire|bind|unbind|draft|drafts|promote`, `session skip|show|joint`

---

## Uyumluluk ve Testler

Tam uyumluluk matrisi için [docs/compatibility.md](../compatibility.md) dosyasına bakın. 56 otomatik testi çalıştırmak için:
```sh
python3 -m unittest discover -s tests -v
```

Proje işinize yaradıysa **Star** ⭐ vermeyi unutmayın! Lisans: [MIT](../../LICENSE).
