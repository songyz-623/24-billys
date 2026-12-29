<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys" width="100%" />

# 24 Billys

**Switch your AI. Keep your team.**

[![CI](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml/badge.svg)](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)

[English](../../README.md) · [简体中文](../../docs/i18n/README.zh-CN.md) · [繁體中文](../../docs/i18n/README.zh-TW.md) · [日本語](../../docs/i18n/README.ja.md) · [한국어](../../docs/i18n/README.ko.md) · [Español](../../docs/i18n/README.es.md) · [Türkçe](../../docs/i18n/README.tr.md) · **Русский** · [Tiếng Việt](../../docs/i18n/README.vi.md)

</div>

24 Billys хранит команду ИИ проекта локально в Markdown и SQLite. При смене инструмента можно найти исполнителя, файлы, решения и незавершённые задачи.

> Вчера разработчик интерфейса закончил страницу оплаты в Claude Code. Сегодня вы открываете Codex и просите «Сделай ту кнопку чуть синее».

Билли найдёт исполнителя и файл и свяжет правку с прошлой работой. Если истории нет, он может выполнить простую правку сам. Без ответа пользователя оценка остаётся неизвестной.

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

## Попробуйте в проекте

Нужен Python 3.9 или новее с SQLite. Запустите демо из этого репозитория, остановите его с помощью Ctrl+C и перейдите в проект. Для ядра не нужны сторонние пакеты, аккаунт или дополнительные ключи API.

```sh
python3 billy ui --demo
```

**Перед обновлением остановите старые версии и сохраните полную копию каталога `.billy/`. Автоматическая копия включает только SQLite. Старые версии не смогут записывать данные в новую базу.** [↗](../../docs/DATA.md)

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang ru &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

## Шесть основных команд

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | Начните с Билли или проверьте имеющуюся команду. |
| `billy scan` | Проверьте стек и предложения по ролям перед применением. |
| `billy status` | Проверьте команду, память, среду и режим поиска. |
| `billy resume` | Найдите текущие задачи, препятствия, решения и результаты. |
| `billy ui` | Изучите роли, задачи, сеансы, память и передачу работы на пиксельной сцене. |
| `billy doctor` | Проверьте пути запуска, версии и события хуков. |

## Подключение помощника

Выполните первую команду из этого репозитория для установки правил выбранных инструментов. Вторая удаляет правила, сохраняя данные. Skill можно установить отдельно.

```sh
python3 install.py --project /path/to/your-project --agents codex claude-code
```

```sh
python3 install.py --project /path/to/your-project --uninstall
```

[SKILL.md](../../skills/24-billys/SKILL.md) · [Codex](../../.codex-plugin/plugin.json) · [Claude Code](../../.claude-plugin/plugin.json) · [CLI](../../install.py)

### Плагин Codex

Первая установка из GitHub. Если `billy-local` указывает на локальную папку, сначала [смените источник](../DATA.md#codex).

```sh
codex plugin marketplace add songyz-623/24-billys --ref main
codex plugin add 24-billys@billy-local
```

Перед обновлением остановите старые процессы и создайте полную резервную копию данных проекта.

```sh
codex plugin marketplace upgrade billy-local
codex plugin list -m billy-local --json
```

В новом сеансе запустите `billy doctor`. Для отката восстановите прежнюю версию плагина вместе с данными до обновления.

## Что сохраняется

Для мелких правок достаточно краткой сводки. Отдельные сеансы доступны при поддержке инструмента. Записи проекта общие, доступ к исходным диалогам зависит от приложения. Проверьте снимки и карточки ролей перед публикацией.

## Проверка и ограничения

В тестах использованы синтетические истории. На простых задачах объём контекста может вырасти. Реальные затраты и удержание пользователей пока не измерены.

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[Пример](../../docs/WALKTHROUGH.md) · [Команды](../../skills/24-billys/references/commands.md) · [Перенос и приватность](../../docs/DATA.md) · [Совместимость](../../docs/compatibility.md) · [Проверка](../../docs/ACCEPTANCE.md) · [План](../../docs/ROADMAP.md) · [Участие](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
