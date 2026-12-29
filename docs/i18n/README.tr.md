<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys" width="100%" />

# 24 Billys

**Switch your AI. Keep your team.**

[![CI](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml/badge.svg)](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)

[English](../../README.md) · [简体中文](../../docs/i18n/README.zh-CN.md) · [繁體中文](../../docs/i18n/README.zh-TW.md) · [日本語](../../docs/i18n/README.ja.md) · [한국어](../../docs/i18n/README.ko.md) · [Español](../../docs/i18n/README.es.md) · **Türkçe** · [Русский](../../docs/i18n/README.ru.md) · [Tiếng Việt](../../docs/i18n/README.vi.md)

</div>

24 Billys, projenin yapay zekâ ekibini yerel Markdown dosyaları ve SQLite içinde saklar. Araç değiştirdiğinizde sorumluları, dosyaları, kararları ve yarım kalan işleri bulabilirsiniz.

> Dün ön yüz geliştiricisi ödeme ekranını teslim etti. Bugün aynı projeyi başka bir düzenleyicide açıp “Şu düğmeyi biraz daha mavi yap” diyorsunuz.

Billy önceki sorumluyu ve dosyayı bulup değişikliği eski teslimata bağlar. İlgili geçmiş yoksa küçük düzeltmeyi kendisi yapar. Yanıt verilmediyse değerlendirme belirsiz kalır.

[Skill](#skill) · [Proje kuralları](#project) · [CLI](#terminal) · [Yerleşik eklentiler](#plugins) · [Güncelleme ve kaldırma](#upgrade) · [Piksel sahnesi](#stage) · [Komut rehberi](#commands)

[Claude Code](#project) · [Cursor](#project) · [Gemini CLI](#project) · [GitHub Copilot](#project) · [Google Antigravity](#project) · [Hermes Agent](#project) · [Kimi Code CLI](#project) · [OpenAI Codex](#project) · [OpenCode](#project) · [Trae](#project) · [CLI](#terminal)

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

<a id="start"></a>

## Çalışma biçiminizi seçin

Tek bir yöntem yeterli. Billy’yi gerektiğinde çağırmak için Skill, aracın iş birliği kurallarını okuması için proje kurulumu kullanın. Yalnızca terminalden de çalışabilirsiniz.

**macOS · Linux · Windows** · Python 3.9+ · SQLite

**Güncellemeden önce eski sürümleri durdurup `.billy/` dizininin tamamını yedekleyin. Otomatik yedek yalnızca SQLite verilerini içerir. Eski sürümler yeni veritabanına yazamaz.** [↗](../../docs/DATA.md)

<a id="skill"></a>

### Agent Skills

Node.js kuruluysa hedef projede şu komutu çalıştırıp araçlarınızı seçin. Elle kurulum için [skills/24-billys/](../../skills/24-billys/) klasörünün tamamını aracın beceri dizinine kopyalayın.

```sh
npx skills add songyz-623/24-billys --list
npx skills add songyz-623/24-billys --skill 24-billys
```

Genel kurulum için `-g` ekleyin.

<a id="project"></a>

### Proje kuralları

Kurulumu bu depodan çalıştırın. `all` yerine tablodan bir veya birkaç adı boşlukla ayırarak yazabilirsiniz. Yollar hedef projenin köküne göredir.

```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys
python3 install.py --project "/path/to/your-project" --agents all
```

| Araç | install.py | Proje kural dosyası | Skill / CLI |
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

Örnekleri kaynak dizininde çalıştırın. Tek bir `--agents` seçeneğinden sonra birden çok araç belirtebilirsiniz.

```sh
python3 install.py --project "/path/to/your-project" --agents cursor gemini opencode
```

<a id="terminal"></a>

### CLI · Demoyu deneyin

SQLite destekli Python 3.9 veya üstünü kullanın. Demoyu bu depoda başlatın, Ctrl+C ile durdurun ve hedef projeye geçin. Çekirdek harici paket, hesap veya ek API anahtarı gerektirmez.

```sh
python3 billy ui --demo
```

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang tr &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

<details>
<summary><strong>Genel Skill ve terminal başlatıcısı</strong></summary>

Genel beceri dizini olan araçlar için `--global-hosts` kullanın. Başlatıcı bu depoya bağlıdır. Depoyu saklayın ve PATH’e `~/.local/bin` ekleyin.

```sh
python3 install.py --install-cli
```

```sh
python3 install.py --global-hosts all
```

</details>

<a id="plugins"></a>

### Yerleşik eklentiler

Aracınızın eklenti mağazasını seçin. Aracı yeniden başlatın ve yeni bir oturumda `billy doctor` ile Hook olaylarının alındığını kontrol edin.

| Araç | Kurulum | Güncelleme |
| --- | --- | --- |
| [Claude Code](../../.claude-plugin/marketplace.json)<br>[24-billys](../../.claude-plugin/plugin.json) | `claude plugin marketplace add songyz-623/24-billys`<br>`claude plugin install 24-billys@24-billys` | `claude plugin marketplace update 24-billys`<br>`claude plugin update 24-billys@24-billys` |
| [OpenAI Codex](../../.agents/plugins/marketplace.json)<br>[billy-local](../DATA.md#codex) | `codex plugin marketplace add songyz-623/24-billys --ref main`<br>`codex plugin add 24-billys@billy-local` | `codex plugin marketplace upgrade billy-local`<br>`codex plugin list -m billy-local --json` |

<a id="upgrade"></a>

### Güncelleme ve kaldırma

`install.py` kullandıysanız depoyu güncelleyip aynı kurulum komutunu çalıştırın. Kuralları kaldırmak ekip verilerini korur. Genel Skill güncellemesinde `-p` yerine `-g` kullanın.

Yeni bir oturumda `billy doctor` çalıştırın. Geri dönmek için eski eklentiyi ve güncelleme öncesindeki verileri birlikte geri yükleyin.

| Araç | Güncelleme | Kaldırma |
| --- | --- | --- |
| Agent Skills | `npx skills update 24-billys -p`<br>`npx skills update 24-billys -g` | `npx skills remove 24-billys`<br>`npx skills remove 24-billys -g` |
| Proje kuralları | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --project "/path/to/your-project" --uninstall` |
| Genel Skill ve terminal başlatıcısı | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --global-hosts all --uninstall`<br>`python3 install.py --install-cli --uninstall` |
| Claude Code | [↑](#plugins) | `claude plugin uninstall 24-billys@24-billys --keep-data` |
| OpenAI Codex | [↑](#plugins) | `codex plugin remove 24-billys@billy-local` |

<a id="stage"></a>

## Piksel sahnesi · `billy ui`

| Piksel sahnesi | Oturumlar ve alt ajanlar |
| --- | --- |
| ![Piksel sahnesi](../../assets/spotlight-ui.png) | ![Oturumlar ve alt ajanlar](../../assets/spotlight-subagents.png) |
| Görevi görmek için karaktere tıklayın. Görevi açarak doğrulama kanıtlarını, devirleri ve devam komutunu görebilirsiniz. Işık kapalıyken görev onay bekliyor olabilir. | Araç, rol, dosya veya oturum kimliği ile arayın. Yerel kaynak doğrulanabiliyorsa konuşma ve alt oturumlar görüntülenebilir. Çevrimdışı HTML kişisel notlar içerebilir. |

`http://127.0.0.1:9871/<project>` · `billy ui --stop` · [Spotlight](../SPOTLIGHT.md)

[Ekibimiz](../TEAM.md) · [Rol kartları](../../.billy/roles/)

<a id="workflow"></a>

## Billy işleri nasıl paylaştırır?

Adını *The Minds of Billy Milligan* kitabından alan projede başlangıçta yalnızca Billy vardır. İşler tekrarlandıkça Billy kendi sorumlulukları, yöntemleri ve belleği olan uzmanlar önerebilir.

**Kurulumdan sonra projenizi açıp Billy’ye şöyle sorabilirsiniz**

> Ödeme sayfasını en son kim düzenledi, hangi dosyalar değişti ve hangi kontroller kaldı? Yeni rol oluşturmadan önce önerini göster.

Önerileri `billy scan` ile inceleyip rolleri seçin. Adı değişen rolün kimliği korunur. Başka bir projeye aktarılacak yöntem ve tercihleri önceden inceleyebilirsiniz.

Takvim prototipinde tasarımcı etkileşim kısıtlarını, pazarlama sorumlusu hedef kitleyi ve ürün kararlarını alır. Devir kaydında prototip dosyası, henüz kararlaştırılmamış bildirim biçimi ve sonraki adım yer alır.

```mermaid
flowchart TD
    U["İstek"] --> B["Billy · route"]
    B --> D["Doğrudan düzenleme"]
    B --> O["Önceki sorumlu"]
    B --> P["Rol önerisi"]
    O --> R["brief · light / continue / isolated"]
    P --> R
    R --> F["Kontrol ve devir · finish"]
    F --> DB[(".billy/ · SQLite + Markdown")]
    DB --> C["resume"]
    C --> B
```

Duraklatılan işe aynı kimlikle devam edin. Teslim sonrası değişiklikleri önceki göreve bağlayın. Zorunlu kontroller için kanıt gerekir. Teslim, onay ve geri bildirim ayrı kaydedilir.

Kararlar kişisel (`private`), seçili üyelerle paylaşılan (`shared`) veya tüm ekibe açık (`public`) olabilir. Düzeltmeden önce kaynağı inceleyin. Denenmiş yöntemleri Skill taslağına dönüştürüp inceleme sonrası role bağlayabilirsiniz.

## Neler taşınır?

Küçük değişikliklerde kısa özetler, destekleyen araçlarda bağımsız oturumlar kullanılır. Proje kayıtları araçlar arasında paylaşılır. Özgün konuşmalara erişim kullanılan araca bağlıdır. Paylaşmadan önce görüntüleri ve rol kartlarını kontrol edin.

<a id="commands"></a>

## Komut rehberi

Örneklerde `billy` terminal komutudur. Yalnızca Skill veya eklenti kurduysanız asistandan paketteki betiği çalıştırmasını isteyin. Proje kurulumunda yerel betiği de kullanabilirsiniz.

`billy` · `python3 /path/to/24-billys/billy` · `python3 .billy/runtime/scripts/billy_cli.py`

### Altı temel komut

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | Billy ile başlayın veya mevcut ekibi inceleyin. |
| `billy scan` | Teknoloji ve rol değişikliklerini uygulamadan önce inceleyin. |
| `billy status` | Ekibi, belleği, ortamı ve arama yöntemini kontrol edin. |
| `billy resume` | Açık işleri, engelleri, kararları ve son teslimatları bulun. |
| `billy ui` | Piksel sahnesinde rolleri, görevleri, oturumları, belleği ve devirleri inceleyin. |
| `billy doctor` | Çalışma yollarını, sürümleri ve kanca etkinliklerini kontrol edin. |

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

* `list` / `show <rol>` / `create <meslek> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]`
* `edit <rol> [...]` / `personality <rol> "..."` / `rename <rol> <yeni_meslek>` / `learn <rol> "<yöntem>"`
* `sleep <rol>` / `wake <rol>` / `merge <kaynak> <hedef>` / `delete-preview <rol>` / `delete <rol> [--keep-shared id]`
* `export <rol> [--preview] [--include-memory ID] [--dest ...]` / `import <ad_veya_yol> [--as ...]`

</details>

<details>
<summary><strong>billy memory · handoff · skill · session</strong></summary>

* **Bellek (`memory`)**: `add` / `explain` / `correct` / `freeze` / `adopt` / `candidates` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **Devir Teslim (`handoff`)**: `list` / `show` / `create` / `accept` / `done` / `cancel`
* **Yetenek (`skill`)**: `scan` / `search` / `acquire` / `bind` / `unbind` / `draft` / `drafts` / `promote`
* **Oturum (`session`)**: `list` / `skip <sid> <turn>` / `show <sid>` / `joint <rol1> <rol2>`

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

## Proje dosyaları

```text
.billy/
├── billy.db                 # Birleşik SQLite DB (WAL + FTS5: bellek, handoff, oturum, olaylar)
├── config.json              # Proje ayarları
├── roles/                   # Düzenlenebilir Markdown rol kartları
├── skills/                  # Kendi üretilen proje skill'leri (_drafts/ taslaklar için)
├── skill-data/              # SHA256 doğrulamalı harici skill anlık görüntüleri ve denemeler
├── backups/                 # SQLite
└── runtime/                 # install.py ile kurulan bağımlılıksız yerel çalışma zamanı
```

## Ölçümler ve sınırlar

Deneyler yapay geçmiş kullanır. Küçük görevlerde bağlam büyüyebilir. Gerçek ücretler ve uzun vadeli kullanım henüz ölçülmedi.

<details>
<summary><strong>Testleri çalıştırın</strong></summary>

```sh
python3 -m unittest discover -s tests -v
python3 benchmarks/quality.py
```

[install.py · Araç](../../tests/test_portability_v3.py) · [Claude Code](../../.claude-plugin/marketplace.json) · [Codex CLI](../../tools/check_codex_upgrade.py)

</details>

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[Örnek](../../docs/WALKTHROUGH.md) · [Komutlar](../../skills/24-billys/references/commands.md) · [Taşıma ve gizlilik](../../docs/DATA.md) · [Uyumluluk](../../docs/compatibility.md) · [Doğrulama](../../docs/ACCEPTANCE.md) · [Yol haritası](../../docs/ROADMAP.md) · [Katkı](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
