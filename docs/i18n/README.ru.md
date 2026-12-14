<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys Banner" width="100%" />

# 24 Billys

**Превратите любого AI-агента для разработки в саморазвивающуюся команду специалистов с изолированным контекстом — без серверов, без зависимостей и без лишних API-ключей.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/Зависимости-Ноль%20(Stdlib%20%2B%20SQLite)-2ea44f.svg)](#почему-24-billys)
[![Tests: 63 Passing](https://img.shields.io/badge/Тесты-63%20пройдено-2ea44f.svg)](#совместимость-и-тесты)
[![Agents](https://img.shields.io/badge/Агенты-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](../compatibility.md)

[English](../../README.md) | [简体中文](./README.zh-CN.md) | [繁體中文](./README.zh-TW.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Español](./README.es.md) | [Türkçe](./README.tr.md) | **Русский** | [Tiếng Việt](./README.vi.md)

</div>

---

Вдохновлённый книгой *«Таинственная история Билли Миллигана»*, **24 Billys** добавляет в каждый проект базового координатора — **Билли (Billy)**. По мере поступления задач он динамически «расщепляет» нужных специалистов (Дизайнер, PM, Архитектор, Frontend, Backend, QA, Продажи/Рост, Аудитор безопасности или любую пользовательскую профессию), выводит нужную роль в **«Пятно» (изолированный контекст субагента)** и связывает команду через **структурированные передачи задач (handoffs), компактную память в SQLite и самогенерируемые навыки (skills)**.

> **Хватит смешивать UI-эстетику, миграции БД, чек-листы QA и маркетинговые тексты в одном перегруженном окне чата.**
> Один проект. Одна растущая команда. Чистый контекст для каждого специалиста. Работает во всех популярных AI-агентах.


---

## Визуализатор «The Spot» в реальном времени (`billy ui`)

Только стандартная библиотека Python (без npm, React и CDN): наблюдайте за прожектором, передачами задач и RBAC-изоляцией памяти вживую.

<p align="center">
  <img src="../../assets/spotlight-demo.gif" alt="24 Billys Live Spotlight Visualizer" width="100%" />
</p>

```sh
./billy ui --demo   # Interactive multi-host walkthrough (isolated sandbox)
billy ui            # Single-port multi-project Hub (http://127.0.0.1:9871/<project>)
billy ui --stop     # Stop the background Spotlight UI Hub
```

---

## Быстрая установка и обновление за 30 секунд

**Требования:** macOS / Linux / Windows, **Python 3.9+** (без `pip install`, Docker, MCP-сервера и дополнительных API-ключей).

### 1. Универсальный Agent Skill (Рекомендуется — одна строка для всех агентов)
```sh
# Установить в проект (добавьте -g для глобальной установки)
npx skills add songyz-623/24-billys

# Проверить список навыков перед установкой
npx skills add songyz-623/24-billys --list

# Безопасное обновление (роли, память и handoffs в .billy/ не затрагиваются!)
npx skills update 24-billys -p      # в проекте
npx skills update 24-billys -g      # глобально

# Удаление
npx skills remove 24-billys
```

### 2. Маркетплейсы плагинов (Автоматические Hooks сессий)
```sh
# Claude Code
claude plugin marketplace add songyz-623/24-billys && claude plugin install 24-billys && claude plugin update 24-billys

# OpenAI Codex
codex plugin marketplace add songyz-623/24-billys && codex plugin add 24-billys@billy-local
```

### 3. Установщик правил проекта и автономный CLI (`install.py`)
```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys

python3 install.py --project "/path/to/your-project" --agents all
python3 install.py --global-hosts all --install-cli
```

---

## Как это работает (Архитектура «Пятно / The Spot»)

```mermaid
flowchart TD
    U[Ваш запрос] --> B["Билли Billy (Маршрутизатор главной сессии)"]
    B -->|"1. billy route"| CLI["billy CLI (Локальный движок без зависимостей)"]
    CLI <--> DB[(".billy/billy.db\nSQLite WAL + FTS5")]
    CLI <--> CARDS[".billy/roles/*.md & .billy/skills/"]
    B -->|"Мелкая задача"| DIRECT[Билли выполняет сам]
    B -->|"Профильная задача: billy brief"| SUB["Новый изолированный Субагент ('Пятно')\nКарточка роли + Границы + Навыки\n+ Релевантная память + Входящий Handoff"]
    SUB -->|"Параллельное или последовательное выполнение"| OUT[Дизайн / Прототип / Код / Тесты / GTM-план]
    SUB -->|"3. billy finish"| CLI
    CLI -->|"Атомарный Handoff + Выжимка памяти + ID сессии"| DB
    SUB -->|"Краткий результат"| B
    B -->|"Итоговый отчёт / следующая передача"| U
```

### Реальный сценарий работы
1. Вы пишете: *«Хочу сделать календарь с напоминаниями — нужен простой дизайн и интерактивный прототип.»*
2. **Билли** вызывает `route`, предлагает выделить **Дизайнера** (с бэкграундом, навыками, границами `Do`/`Don't` и вкусом) и запускает его в изолированном субагенте.
3. По ходу дела вы добавляете: *«Подключи с самого старта гения по продажам и росту, чтобы он понимал продукт с первого дня.»*
4. **Билли** сразу создаёт роль **Продажи**, собирает **параллельные брифы в «Пятно»** для **Дизайнера** и **Продаж** и запускает их одновременно в отдельных контекстах — Дизайнер фокусируется на UX без маркетингового шума, а Продажи разбирают дизайн-документ и готовят позиционирование без CSS-деталей.
5. Каждый специалист завершает работу через `billy finish`, сохраняя **Handoff-пакет**, **краткие выводы в памяти** и **реальный ID сессии хоста**.

---

## Почему 24 Billys?

| Возможность | Статические наборы промптов / Один агент | **24 Billys (v2)** |
| :--- | :--- | :--- |
| **Формирование команды** | Навязывает 15 ролей с первого дня | Начинает с **Билли** и динамически предлагает/создаёт специалистов по задачам (`ask` / `auto`) |
| **Изоляция контекста** | UI, БД, тесты и маркетинг засоряют один чат | **Жёсткая изоляция субагентов** + `brief` с бюджетом токенов + **Handoff-пакеты** |
| **Система памяти** | Полные логи чатов или плоский Markdown | Один файл **SQLite (WAL + FTS5)**: выжимки + указатель `session_id` + взвешенный поиск по нескольким словам |
| **Доступ и чистота** | Все видят всё; старые решения мешают | 3 уровня доступа (`private`/`shared`/`public`) + `BILLY_READER` + цепочки `supersede` + `consolidate` + откат `session skip` |
| **Характер ролей** | Искусственные фразы-штампы | **Эволюция на фактах**: фиксация реальных споров и компромиссов (`decisions`) + `role.reflect` |
| **Экосистема навыков** | Ручное копирование | **Кросс-хост сканирование** + проверка OSS-лицензий и SHA256 + двойная проверка + **самогенерация навыков (`draft` → `promote`)** |
| **Единая команда между IDE** | Изоляция в каждом инструменте | **Общая папка `.billy/`** для Antigravity, Claude Code, Codex, Cursor, Trae, OpenCode, Kimi, Hermes и CLI |
| **Инфраструктура** | MCP / Docker / Векторная БД | **Ноль.** Только стандартная библиотека Python 3.9+ и один файл `.db`. |

---

## Ключевые преимущества

* **Читаемые Markdown-карточки + надёжная SQLite**: Роли редактируются прямо в `.billy/roles/<Роль>.md`, а память, handoffs и трассировка сессий живут в `.billy/billy.db` (WAL + FTS5).
* **Единый мозг проекта между IDE**: Переключайтесь между Antigravity, Claude Code, Codex, Cursor, Trae, OpenCode, Kimi, Hermes и CLI без потери контекста команды.
* **Защита названий профессий**: Не позволяет LLM плодить одноразовые роли вроде «Сделать прототип»; поддерживает переименование с сохранением ID.
* **Слияние и перенос ролей**: `persona merge` без потерь объединяет пересекающиеся роли; `persona export/import` переносит зрелого специалиста (только `portable`-предпочтения, без секретов проекта) в новый репозиторий.
* **Самогенерация навыков и HTML-дашборд**: `skill draft` → `skill promote` и автономная доска `billy dashboard --out-html .billy/dashboard.html`.
* **Автоматическая миграция с v1 без потерь**: `init` и `install.py` бережно переносят старые данные v1.

---

## Полный справочник команд

Все команды поддерживают `--json` и принимают имя роли или ID (`role_...`). Полная JSON-схема: [commands.md](../../skills/24-billys/references/commands.md).

### Основной цикл
| Команда | Описание |
| :--- | :--- |
| `billy init [--mode project\|global] [--split-mode ask\|auto] [--style pragmatic\|balanced\|immersive] [--no-migrate]` | Инициализирует `.billy/` (автомиграция v1) |
| `billy status` / `billy config [...]` | Статус команды / изменение настроек проекта |
| `billy route --task "<задача>"` | Локальная маршрутизация без затрат LLM и предложение ролей |
| `billy brief <роль> --task "<задача>" [--handoff <id>] [--budget 2500]` | Сборка изолированного 6-секционного брифа для субагента |
| `billy finish <роль> --task "..." --outcome "..." [--to ...] [--deliverable ...] [--decision ...] [--risk ...] [--next-action ...] [--remember ...] [--remember-shared ...] [--learn ...] [--complete-handoff <id>] [--sid ...] [--turn ...]` | Атомарное завершение: handoff, выжимки памяти и ID сессии |
| `billy dashboard [--out-md <путь>] [--out-html <путь>]` / `billy migrate-v1` | Экспорт доски команды / ручная миграция v1 |

<details>
<summary><strong>Управление ролями (<code>billy persona ...</code> — 13 команд)</strong></summary>

* `list` / `show <роль>` / `create <профессия> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]`
* `edit <роль> [...]` / `personality <роль> "..."` / `rename <роль> <новая_профессия>` / `learn <роль> "<метод>"`
* `sleep <роль>` / `wake <роль>` / `merge <источник> <цель>` / `delete-preview <роль>` / `delete <роль> [--keep-shared id]`
* `export <роль> [--dest ...]` / `import <имя_или_путь> [--as ...]`

</details>

<details>
<summary><strong>Память, Handoffs, Навыки и Сессии (26 команд)</strong></summary>

* **Память (`memory`)**: `add` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **Передачи (`handoff`)**: `list` / `show` / `create` / `accept` / `done` / `cancel`
* **Навыки (`skill`)**: `scan` / `search` / `acquire` / `bind` / `unbind` / `draft` / `drafts` / `promote`
* **Сессии (`session`)**: `skip <sid> <turn>` / `show <sid>` / `joint <роль1> <роль2>`

</details>

---

## Структура проекта (`.billy/`)

```text
.billy/
├── billy.db                 # Единая БД SQLite (WAL + FTS5: память, handoffs, сессии, события)
├── config.json              # Настройки проекта
├── roles/                   # Редактируемые Markdown-карточки ролей
├── skills/                  # Самогенерируемые навыки проекта (_drafts/ для черновиков)
├── skill-data/              # SHA256-снимки внешних навыков и результаты проверок
└── runtime/                 # Автономный локальный раннер от install.py
```

---

## Совместимость и тесты

Полная таблица совместимости — в [docs/compatibility.md](../compatibility.md). Запуск всех 56 автотестов:
```sh
python3 -m unittest discover -s tests -v
```

Если проект оказался полезен — поставьте **Star** ⭐! Лицензия: [MIT](../../LICENSE).

---

## Сообщество

* **Присоединяйтесь к Discord**: [![Join Discord](https://img.shields.io/badge/Discord-Сообщество-5865F2?logo=discord&logoColor=white)](https://discord.gg/X2KjFsBKq)
