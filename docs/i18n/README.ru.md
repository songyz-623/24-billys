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

> Вчера разработчик интерфейса закончил страницу оплаты. Сегодня вы открываете тот же проект в другом редакторе и просите «Сделай ту кнопку чуть синее».

Билли найдёт исполнителя и файл и свяжет правку с прошлой работой. Если истории нет, он может выполнить простую правку сам. Без ответа пользователя оценка остаётся неизвестной.

[Skill](#skill) · [Правила проекта](#project) · [CLI](#terminal) · [Плагины](#plugins) · [Обновление и удаление](#upgrade) · [Пиксельная сцена](#stage) · [Справочник команд](#commands)

[Claude Code](#project) · [Cursor](#project) · [Gemini CLI](#project) · [GitHub Copilot](#project) · [Google Antigravity](#project) · [Hermes Agent](#project) · [Kimi Code CLI](#project) · [OpenAI Codex](#project) · [OpenCode](#project) · [Trae](#project) · [CLI](#terminal)

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

<a id="start"></a>

## Выберите способ работы

Достаточно одного способа. Используйте навык для вызова по запросу или установите в проект правила совместной работы. Можно обойтись и терминалом.

**macOS · Linux · Windows** · Python 3.9+ · SQLite

**Перед обновлением остановите старые версии и сохраните полную копию каталога `.billy/`. Автоматическая копия включает только SQLite. Старые версии не смогут записывать данные в новую базу.** [↗](../../docs/DATA.md)

<a id="skill"></a>

### Agent Skills

Если есть Node.js, запустите команду в целевом проекте и выберите инструменты. Для ручной установки скопируйте всю папку [skills/24-billys/](../../skills/24-billys/) в каталог навыков вашего инструмента.

```sh
npx skills add songyz-623/24-billys --list
npx skills add songyz-623/24-billys --skill 24-billys
```

Для глобальной установки добавьте `-g`.

<a id="project"></a>

### Правила проекта

Запустите установщик из этого репозитория. Вместо `all` можно указать одно или несколько имён из таблицы через пробел. Пути указаны от корня целевого проекта.

```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys
python3 install.py --project "/path/to/your-project" --agents all
```

| Инструмент | install.py | Файлы правил | Skill / CLI |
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

Запускайте примеры из каталога исходного кода. Для нескольких инструментов перечислите их после одного `--agents`.

```sh
python3 install.py --project "/path/to/your-project" --agents cursor gemini opencode
```

<a id="terminal"></a>

### CLI · Демонстрация

Нужен Python 3.9 или новее с SQLite. Запустите демо из этого репозитория, остановите его с помощью Ctrl+C и перейдите в проект. Для ядра не нужны сторонние пакеты, аккаунт или дополнительные ключи API.

```sh
python3 billy ui --demo
```

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang ru &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

<details>
<summary><strong>Глобальный навык и CLI</strong></summary>

Для инструментов с глобальным каталогом навыков используйте `--global-hosts`. Команда запуска ссылается на этот репозиторий. Сохраните его и добавьте `~/.local/bin` в PATH.

```sh
python3 install.py --install-cli
```

```sh
python3 install.py --global-hosts all
```

</details>

<a id="plugins"></a>

### Плагины

Выберите каталог своего инструмента. Перезапустите его и в новом сеансе выполните `billy doctor`, чтобы проверить, поступают ли события хуков.

| Инструмент | Установка | Обновление |
| --- | --- | --- |
| [Claude Code](../../.claude-plugin/marketplace.json)<br>[24-billys](../../.claude-plugin/plugin.json) | `claude plugin marketplace add songyz-623/24-billys`<br>`claude plugin install 24-billys@24-billys` | `claude plugin marketplace update 24-billys`<br>`claude plugin update 24-billys@24-billys` |
| [OpenAI Codex](../../.agents/plugins/marketplace.json)<br>[billy-local](../DATA.md#codex) | `codex plugin marketplace add songyz-623/24-billys --ref main`<br>`codex plugin add 24-billys@billy-local` | `codex plugin marketplace upgrade billy-local`<br>`codex plugin list -m billy-local --json` |

<a id="upgrade"></a>

### Обновление и удаление

При установке через `install.py` обновите репозиторий и повторите исходную команду. Удаление правил сохраняет данные команды. Для обновления глобального навыка замените `-p` на `-g`.

В новом сеансе запустите `billy doctor`. Для отката восстановите прежнюю версию плагина вместе с данными до обновления.

| Инструмент | Обновление | Удаление |
| --- | --- | --- |
| Agent Skills | `npx skills update 24-billys -p`<br>`npx skills update 24-billys -g` | `npx skills remove 24-billys`<br>`npx skills remove 24-billys -g` |
| Правила проекта | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --project "/path/to/your-project" --uninstall` |
| Глобальный навык и CLI | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --global-hosts all --uninstall`<br>`python3 install.py --install-cli --uninstall` |
| Claude Code | [↑](#plugins) | `claude plugin uninstall 24-billys@24-billys --keep-data` |
| OpenAI Codex | [↑](#plugins) | `codex plugin remove 24-billys@billy-local` |

<a id="stage"></a>

## Пиксельная сцена · `billy ui`

| Пиксельная сцена | Сеансы и субагенты |
| --- | --- |
| ![Пиксельная сцена](../../assets/spotlight-ui.png) | ![Сеансы и субагенты](../../assets/spotlight-subagents.png) |
| Нажмите на персонажа, чтобы увидеть его работу. Откройте задачу для просмотра проверок, передачи дел и команды возобновления. При ожидании одобрения подсветка гаснет. | Ищите по инструменту, роли, файлу или ID сеанса. Если локальный источник подтверждён, доступны исходный диалог и дочерние сеансы. HTML для автономного просмотра может содержать личные записи. |

`http://127.0.0.1:9871/<project>` · `billy ui --stop` · [Spotlight](../SPOTLIGHT.md)

[Наша команда](../TEAM.md) · [Карточки ролей](../../.billy/roles/)

<a id="workflow"></a>

## Как Билли распределяет задачи

Название отсылает к книге «Множественные умы Билли Миллигана». В начале проекта есть только Билли. Для повторяющихся задач он может предложить специалистов со своими обязанностями, методами и памятью.

**После установки откройте проект и попросите Билли**

> Посмотри, кто делал страницу оплаты, какие файлы менялись и что ещё надо проверить. Предложи новые роли до их создания.

Посмотрите предложения с помощью `billy scan` и выберите роли. При переименовании ID сохраняется. Перед экспортом проверьте, какие методы и предпочтения перейдут в другой проект.

При разработке календаря дизайнер получает требования к интерфейсу, а маркетолог · описание аудитории и решения о продукте. При передаче работы остаются файл прототипа, открытый вопрос об уведомлениях и следующий шаг.

```mermaid
flowchart TD
    U["Запрос"] --> B["Billy · route"]
    B --> D["Прямая правка"]
    B --> O["Прежний исполнитель"]
    B --> P["Предложение роли"]
    O --> R["brief · light / continue / isolated"]
    P --> R
    R --> F["Проверка и передача · finish"]
    F --> DB[(".billy/ · SQLite + Markdown")]
    DB --> C["resume"]
    C --> B
```

Продолжите приостановленную задачу с прежним ID. После сдачи свяжите новую правку с исходной задачей. Для обязательной проверки нужны доказательства. Сдача, одобрение и отзыв фиксируются отдельно.

Решение можно оставить себе (`private`), открыть коллегам по выбору (`shared`) или всей команде (`public`). Перед исправлением проверьте источник. Проверенный метод можно оформить как черновик навыка и после проверки назначить роли.

## Что сохраняется

Для мелких правок достаточно краткой сводки. Отдельные сеансы доступны при поддержке инструмента. Записи проекта общие, доступ к исходным диалогам зависит от приложения. Проверьте снимки и карточки ролей перед публикацией.

<a id="commands"></a>

## Справочник команд

В примерах `billy` обозначает команду терминала. Если установлен только навык или плагин, попросите помощника запустить встроенный скрипт. При установке в проект доступен и локальный скрипт.

`billy` · `python3 /path/to/24-billys/billy` · `python3 .billy/runtime/scripts/billy_cli.py`

### Шесть основных команд

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | Начните с Билли или проверьте имеющуюся команду. |
| `billy scan` | Проверьте стек и предложения по ролям перед применением. |
| `billy status` | Проверьте команду, память, среду и режим поиска. |
| `billy resume` | Найдите текущие задачи, препятствия, решения и результаты. |
| `billy ui` | Изучите роли, задачи, сеансы, память и передачу работы на пиксельной сцене. |
| `billy doctor` | Проверьте пути запуска, версии и события хуков. |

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

* `list` / `show <роль>` / `create <профессия> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]`
* `edit <роль> [...]` / `personality <роль> "..."` / `rename <роль> <новая_профессия>` / `learn <роль> "<метод>"`
* `sleep <роль>` / `wake <роль>` / `merge <источник> <цель>` / `delete-preview <роль>` / `delete <роль> [--keep-shared id]`
* `export <роль> [--preview] [--include-memory ID] [--dest ...]` / `import <имя_или_путь> [--as ...]`

</details>

<details>
<summary><strong>billy memory · handoff · skill · session</strong></summary>

* **Память (`memory`)**: `add` / `explain` / `correct` / `freeze` / `adopt` / `candidates` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **Передачи (`handoff`)**: `list` / `show` / `create` / `accept` / `done` / `cancel`
* **Навыки (`skill`)**: `scan` / `search` / `acquire` / `bind` / `unbind` / `draft` / `drafts` / `promote`
* **Сессии (`session`)**: `list` / `skip <sid> <turn>` / `show <sid>` / `joint <роль1> <роль2>`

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

## Файлы проекта

```text
.billy/
├── billy.db                 # Единая БД SQLite (WAL + FTS5: память, handoffs, сессии, события)
├── config.json              # Настройки проекта
├── roles/                   # Редактируемые Markdown-карточки ролей
├── skills/                  # Самогенерируемые навыки проекта (_drafts/ для черновиков)
├── skill-data/              # SHA256-снимки внешних навыков и результаты проверок
├── backups/                 # SQLite
└── runtime/                 # Автономный локальный раннер от install.py
```

## Проверка и ограничения

В тестах использованы синтетические истории. На простых задачах объём контекста может вырасти. Реальные затраты и удержание пользователей пока не измерены.

<details>
<summary><strong>Запуск тестов</strong></summary>

```sh
python3 -m unittest discover -s tests -v
python3 benchmarks/quality.py
```

[install.py · Инструмент](../../tests/test_portability_v3.py) · [Claude Code](../../.claude-plugin/marketplace.json) · [Codex CLI](../../tools/check_codex_upgrade.py)

</details>

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[Пример](../../docs/WALKTHROUGH.md) · [Команды](../../skills/24-billys/references/commands.md) · [Перенос и приватность](../../docs/DATA.md) · [Совместимость](../../docs/compatibility.md) · [Проверка](../../docs/ACCEPTANCE.md) · [План](../../docs/ROADMAP.md) · [Участие](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
