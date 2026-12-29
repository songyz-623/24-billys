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

> Dün ön yüz geliştiricisi ödeme sayfasını Claude Code ile teslim etti. Bugün Codex içinde “Şu düğmeyi biraz daha mavi yap” dediniz.

Billy önceki sorumluyu ve dosyayı bulup değişikliği eski teslimata bağlar. İlgili geçmiş yoksa küçük düzeltmeyi kendisi yapar. Yanıt verilmediyse değerlendirme belirsiz kalır.

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

## Projede deneyin

SQLite destekli Python 3.9 veya üstünü kullanın. Demoyu bu depoda başlatın, Ctrl+C ile durdurun ve hedef projeye geçin. Çekirdek harici paket, hesap veya ek API anahtarı gerektirmez.

```sh
python3 billy ui --demo
```

**Güncellemeden önce eski sürümleri durdurup `.billy/` dizininin tamamını yedekleyin. Otomatik yedek yalnızca SQLite verilerini içerir. Eski sürümler yeni veritabanına yazamaz.** [↗](../../docs/DATA.md)

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang tr &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

## Altı temel komut

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | Billy ile başlayın veya mevcut ekibi inceleyin. |
| `billy scan` | Teknoloji ve rol değişikliklerini uygulamadan önce inceleyin. |
| `billy status` | Ekibi, belleği, ortamı ve arama yöntemini kontrol edin. |
| `billy resume` | Açık işleri, engelleri, kararları ve son teslimatları bulun. |
| `billy ui` | Piksel sahnesinde rolleri, görevleri, oturumları, belleği ve devirleri inceleyin. |
| `billy doctor` | Çalışma yollarını, sürümleri ve kanca etkinliklerini kontrol edin. |

## Geliştirme aracını bağlayın

Bu depoda ilk komut seçilen araçlar için proje kurallarını yükler. İkinci komut verileri koruyarak kuralları kaldırır. Skill ayrı da kurulabilir.

```sh
python3 install.py --project /path/to/your-project --agents codex claude-code
```

```sh
python3 install.py --project /path/to/your-project --uninstall
```

[SKILL.md](../../skills/24-billys/SKILL.md) · [Codex](../../.codex-plugin/plugin.json) · [Claude Code](../../.claude-plugin/plugin.json) · [CLI](../../install.py)

### Codex eklentisi

GitHub üzerinden ilk kurulum. `billy-local` yerel bir klasörü gösteriyorsa önce [kaynağı değiştirin](../DATA.md#codex).

```sh
codex plugin marketplace add songyz-623/24-billys --ref main
codex plugin add 24-billys@billy-local
```

Güncellemeden önce eski işlemleri durdurun ve tüm proje verilerini yedekleyin.

```sh
codex plugin marketplace upgrade billy-local
codex plugin list -m billy-local --json
```

Yeni bir oturumda `billy doctor` çalıştırın. Geri dönmek için eski eklentiyi ve güncelleme öncesindeki verileri birlikte geri yükleyin.

## Neler taşınır?

Küçük değişikliklerde kısa özetler, destekleyen araçlarda bağımsız oturumlar kullanılır. Proje kayıtları araçlar arasında paylaşılır. Özgün konuşmalara erişim kullanılan araca bağlıdır. Paylaşmadan önce görüntüleri ve rol kartlarını kontrol edin.

## Ölçümler ve sınırlar

Deneyler yapay geçmiş kullanır. Küçük görevlerde bağlam büyüyebilir. Gerçek ücretler ve uzun vadeli kullanım henüz ölçülmedi.

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[Örnek](../../docs/WALKTHROUGH.md) · [Komutlar](../../skills/24-billys/references/commands.md) · [Taşıma ve gizlilik](../../docs/DATA.md) · [Uyumluluk](../../docs/compatibility.md) · [Doğrulama](../../docs/ACCEPTANCE.md) · [Yol haritası](../../docs/ROADMAP.md) · [Katkı](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
