<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys Banner" width="100%" />

# 24 Billys

**Herhangi bir yapay zekâ kodlama ajanını kendi kendini geliştiren, bağlamı izole edilmiş bir uzman ekibine dönüştürün — harici sunucu yok, bağımlılık yok, ek API anahtarı yok.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/Bağımlılık-Sıfır%20(Stdlib%20%2B%20SQLite)-2ea44f.svg)](#neden-24-billys)
[![Tests: 63 Passing](https://img.shields.io/badge/Testler-63%20Başarılı-2ea44f.svg)](#uyumluluk-ve-testler)
[![Agents](https://img.shields.io/badge/Ajanlar-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](../compatibility.md)

[English](../../README.md) | [简体中文](./README.zh-CN.md) | [繁體中文](./README.zh-TW.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Español](./README.es.md) | **Türkçe** | [Русский](./README.ru.md) | [Tiếng Việt](./README.vi.md)

</div>

---

*Billy Milligan'ın 24 Kişiliği* kitabından esinlenen **24 Billys**, her projeye varsayılan bir orkestratör persona (**Billy**) kazandırır. Billy, işin gereksinimine göre uzman rolleri (Tasarımcı, Ürün Yöneticisi, Mimar, Frontend, Backend, QA, Satış/Büyüme, Güvenlik Denetçisi veya özel meslekler) dinamik olarak oluşturur, her uzmanı **izole edilmiş bir Subagent bağlamında ("Spot Işığı / The Spot")** çalıştırır ve **yapılandırılmış devir teslimler (handoff), SQLite özet belleği ve kendi ürettiği yeteneklerle (skill)** ekibi yönetir.

> **UI estetiği, veritabanı migrasyonları, QA kontrol listeleri ve büyüme metinlerini tek bir kirlenmiş sohbet penceresine doldurmayı bırakın.**
> Tek proje. Evrimleşen tek ekip. Her uzman için temiz bağlam. Tüm büyük yapay zekâ kodlama ajanlarıyla uyumlu.


---

## Canlı Spotlight Görselleştirici (`billy ui`)

Yalnızca Python standart kütüphanesiyle (npm, React, CDN yok): The Spot sahnesini, rol devirlerini ve RBAC bellek izolasyonunu canlı izleyin.

<p align="center">
  <img src="../../assets/spotlight-demo.gif" alt="24 Billys Live Spotlight Visualizer" width="100%" />
</p>

```sh
./billy ui --demo   # Interactive multi-host walkthrough (isolated sandbox)
billy ui            # Single-port multi-project Hub (http://127.0.0.1:9871/<project>)
billy ui --stop     # Stop the background Spotlight UI Hub
```

---

## 30 Saniyede Kurulum ve Güncelleme

**Gereksinimler:** macOS / Linux / Windows ve **Python 3.9+** (`pip install`, Docker, MCP sunucusu veya ek API anahtarı gerekmez).

### 1. Evrensel Agent Skill (Önerilen — Tüm Ajanlar için Tek Satır)
```sh
# Projeye kurun (global kurulum için -g ekleyin)
npx skills add songyz-623/24-billys

# Kurmadan önce mevcut skill'leri listeleyin
npx skills add songyz-623/24-billys --list

# Yerinde güncelleme (.billy/ içindeki roller, bellekler ve devir teslimler korunur!)
npx skills update 24-billys -p      # proje kapsamı
npx skills update 24-billys -g      # global kapsam

# Kaldırma
npx skills remove 24-billys
```

### 2. Eklenti Pazarları (Otomatik Oturum Hook'ları ile)
```sh
# Claude Code
claude plugin marketplace add songyz-623/24-billys && claude plugin install 24-billys && claude plugin update 24-billys

# OpenAI Codex
codex plugin marketplace add songyz-623/24-billys && codex plugin add 24-billys@billy-local
```

### 3. Proje Kurucusu ve Bağımsız CLI (`install.py`)
```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys

python3 install.py --project "/path/to/your-project" --agents all
python3 install.py --global-hosts all --install-cli
```

---

## Nasıl Çalışır? ("Spot Işığı / The Spot" Mimarisi)

```mermaid
flowchart TD
    U[Kullanıcı İsteği] --> B["Billy (Ana Oturum Yönlendiricisi / Kapı Bekçisi)"]
    B -->|"1. billy route"| CLI["billy CLI (Bağımlılıksız Yerel Motor)"]
    CLI <--> DB[(".billy/billy.db\nSQLite WAL + FTS5")]
    CLI <--> CARDS[".billy/roles/*.md & .billy/skills/"]
    B -->|"Küçük iş"| DIRECT[Billy doğrudan halleder]
    B -->|"Uzmanlık görevi: billy brief"| SUB["Yeni İzole Subagent ('Spot Işığı')\nRol Kartı + Sınırlar + Bağlı Skill'ler\n+ İlgili Bellekler + Gelen Handoff"]
    SUB -->|"Paralel veya sıralı yürütme"| OUT[Tasarım / Prototip / Kod / Test / Büyüme Planı]
    SUB -->|"3. billy finish"| CLI
    CLI -->|"Atomik Handoff + Özet Bellek + Oturum ID"| DB
    SUB -->|"Kısa sonuç"| B
    B -->|"Özet rapor / sonraki aşama"| U
```

### Gerçek Kullanım Senaryosu
1. Şunu istersiniz: *"Takvim hatırlatma uygulaması yapalım — sade bir tasarım ve etkileşimli prototip çıkar."*
2. **Billy** `route` çalıştırır, **Tasarımcı** rolünü (arka plan, yetenekler, `Do`/`Don't` sınırları ve estetik yaklaşımıyla) oluşturup izole Subagent'a atar.
3. Süreç ortasında eklersiniz: *"İlk günden ürünü kavraması için büyüme odaklı bir Satış uzmanı da ekle."*
4. **Billy** anında **Satış** rolünü oluşturur, hem **Tasarımcı** hem **Satış** için **paralel Spot Işığı özetleri** hazırlar ve iki ayrı bağlamda eşzamanlı çalıştırır — Tasarımcı pazarlama gürültüsü olmadan UX'e odaklanır; Satış ise CSS detaylarıyla kirlenmeden tasarım dokümanından konumlandırma ve ilk 100 kullanıcı stratejisi çıkarır.
5. Her rol çıkışta `billy finish` çağırarak **yapılandırılmış Handoff**, **damıtılmış özet bellek** ve gerçek **oturum ID'sini** kaydeder.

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

## Öne Çıkan Özellikler

* **Okunabilir Markdown Kartlar + Sağlam SQLite**: Roller `.billy/roles/<Rol>.md` altında düzenlenebilir; dinamik bellekler, devir teslimler ve oturum izleri `.billy/billy.db` (WAL + FTS5) içinde tutulur.
* **IDE'ler Arası Ortak Proje Beyni**: Aynı projede farklı AI kodlama araçları arasında geçiş yapsanız da ekip ve bellek kesintisiz devam eder.
* **Meslek Adı Koruması**: Tek seferlik görev adlarıyla rol parçalanmasını engeller; ID koruyarak yeniden adlandırmayı destekler.
* **Rol Birleştirme ve Projeler Arası Taşıma**: `persona merge` ile çakışan rolleri kayıpsız birleştirin; `persona export/import` ile yalnızca `portable` tercih belleklerini (proje sırları olmadan) yeni projelere taşıyın.
* **Kendi Kendine Skill Üretimi ve HTML Pano**: `skill draft` → `skill promote` ve `billy dashboard --out-html .billy/dashboard.html`.
* **v1'den Kayıpsız Otomatik Geçiş**: `init` ve `install.py` eski v1 verilerini otomatik olarak v2 veritabanına aktarır.

---

## Tam Komut Referansı

Tüm komutlar `--json` destekler ve rol adı veya ID (`role_...`) kabul eder. Tam JSON şeması: [commands.md](../../skills/24-billys/references/commands.md).

### Ana İş Akışı
| Komut | Açıklama |
| :--- | :--- |
| `billy init [--mode project\|global] [--split-mode ask\|auto] [--style pragmatic\|balanced\|immersive] [--no-migrate]` | `.billy/` başlatır (v1 verilerini otomatik taşır) |
| `billy status` / `billy config [...]` | Ekip durumunu gösterir / ayarları günceller |
| `billy route --task "<görev>"` | Sıfır LLM maliyetli yerel yönlendirme ve rol bölünme önerisi |
| `billy brief <rol> --task "<görev>" [--handoff <id>] [--budget 2500]` | Subagent için token bütçeli 6 parçalı izole özet üretir |
| `billy finish <rol> --task "..." --outcome "..." [--to ...] [--deliverable ...] [--decision ...] [--risk ...] [--next-action ...] [--remember ...] [--remember-shared ...] [--learn ...] [--complete-handoff <id>] [--sid ...] [--turn ...]` | Atomik çıkış: handoff, özet bellek ve oturum ID kaydı |
| `billy dashboard [--out-md <yol>] [--out-html <yol>]` / `billy migrate-v1` | Ekip panosu dışa aktarımı / manuel v1 geçişi |

<details>
<summary><strong>Rol Yönetimi (<code>billy persona ...</code> — 13 komut)</strong></summary>

* `list` / `show <rol>` / `create <meslek> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]`
* `edit <rol> [...]` / `personality <rol> "..."` / `rename <rol> <yeni_meslek>` / `learn <rol> "<yöntem>"`
* `sleep <rol>` / `wake <rol>` / `merge <kaynak> <hedef>` / `delete-preview <rol>` / `delete <rol> [--keep-shared id]`
* `export <rol> [--dest ...]` / `import <ad_veya_yol> [--as ...]`

</details>

<details>
<summary><strong>Bellek, Handoff, Skill ve Oturum Komutları (26 komut)</strong></summary>

* **Bellek (`memory`)**: `add` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **Devir Teslim (`handoff`)**: `list` / `show` / `create` / `accept` / `done` / `cancel`
* **Yetenek (`skill`)**: `scan` / `search` / `acquire` / `bind` / `unbind` / `draft` / `drafts` / `promote`
* **Oturum (`session`)**: `skip <sid> <turn>` / `show <sid>` / `joint <rol1> <rol2>`

</details>

---

## Proje Dizini (`.billy/`)

```text
.billy/
├── billy.db                 # Birleşik SQLite DB (WAL + FTS5: bellek, handoff, oturum, olaylar)
├── config.json              # Proje ayarları
├── roles/                   # Düzenlenebilir Markdown rol kartları
├── skills/                  # Kendi üretilen proje skill'leri (_drafts/ taslaklar için)
├── skill-data/              # SHA256 doğrulamalı harici skill anlık görüntüleri ve denemeler
└── runtime/                 # install.py ile kurulan bağımlılıksız yerel çalışma zamanı
```

---

## Uyumluluk ve Testler

Tam uyumluluk matrisi için [docs/compatibility.md](../compatibility.md) dosyasına bakın. 56 otomatik testi çalıştırmak için:
```sh
python3 -m unittest discover -s tests -v
```

Proje işinize yaradıysa **Star** ⭐ vermeyi unutmayın! Lisans: [MIT](../../LICENSE).

---

## Topluluk

* **Discord Topluluğuna Katıl**: [![Join Discord](https://img.shields.io/badge/Discord-Kat%C4%B1l-5865F2?logo=discord&logoColor=white)](https://discord.gg/X2KjFsBKq)
