<div align="center">

# 24 Billys

**Превратите любого AI-агента для разработки в саморазвивающуюся команду специалистов с изолированным контекстом — без серверов, без зависимостей и без лишних API-ключей.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/Зависимости-Ноль%20(Stdlib%20%2B%20SQLite)-2ea44f.svg)](#почему-24-billys)
[![Tests: 56 Passing](https://img.shields.io/badge/Тесты-56%20пройдено-2ea44f.svg)](#совместимость-и-тесты)
[![Agents](https://img.shields.io/badge/Агенты-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](../compatibility.md)

[English](../../README.md) | [简体中文](./README.zh-CN.md) | [繁體中文](./README.zh-TW.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Español](./README.es.md) | [Türkçe](./README.tr.md) | **Русский** | [Tiếng Việt](./README.vi.md)

</div>

---

Вдохновлённый историей *«Таинственная история Билли Миллигана»*, **24 Billys** добавляет в каждый проект базового координатора — **Билли (Billy)**. По мере поступления задач он динамически «расщепляет» нужных специалистов (Дизайнер, PM, Архитектор, Backend, QA, Продажи/Рост, Аудитор безопасности или любую пользовательскую роль), выводит нужную роль в **«Пятно» (изолированный контекст субагента)** и связывает команду через **структурированные передачи задач (handoffs), компактную память в SQLite и самогенерируемые навыки (skills)**.

---

## Быстрая установка и обновление за 30 секунд

**Требования:** macOS / Linux / Windows, **Python 3.9+** (без `pip install`, Docker, MCP-сервера и дополнительных API-ключей).

```sh
# Универсальная установка в одну строку (Antigravity / Claude Code / Codex / OpenCode / Cursor / Trae / Kimi / Hermes)
npx skills add songyz-623/24-billys

# Безопасное обновление (роли, память и handoffs в .billy/ не затрагиваются)
npx skills update 24-billys -p      # для проекта
npx skills update 24-billys -g      # глобально

# Маркетплейсы плагинов (с автоматическими Hooks сессий)
claude plugin marketplace add songyz-623/24-billys && claude plugin install 24-billys
codex plugin marketplace add songyz-623/24-billys && codex plugin add 24-billys@billy-local

# Установка постоянных правил проекта и автономного CLI (~/.local/bin/billy)
python3 install.py --project "/path/to/your-project" --agents all
python3 install.py --global-hosts all --install-cli
```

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

## Полный справочник команд

Все команды поддерживают `--json` и принимают имя роли или ID (`role_...`). Полная JSON-схема: [commands.md](../../skills/24-billys/references/commands.md).

* **Основной цикл**: `billy init`, `billy status`, `billy config`, `billy route --task "..."`, `billy brief <роль> --task "..."`, `billy finish <роль> --task "..." --outcome "..." [--to ...] [--deliverable ...] [--risk ...] [--remember ...] [--sid ...]`, `billy dashboard --out-html .billy/dashboard.html`, `billy migrate-v1`
* **Управление ролями (`persona`)**: `list` / `show` / `create` / `edit` / `personality` / `rename` / `learn` / `sleep` / `wake` / `merge` / `delete-preview` / `delete` / `export` / `import`
* **Память (`memory`)**: `add` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **Передачи, навыки и сессии**: `handoff list|show|create|accept|done|cancel`, `skill scan|search|acquire|bind|unbind|draft|drafts|promote`, `session skip|show|joint`

---

## Совместимость и тесты

Полная таблица совместимости — в [docs/compatibility.md](../compatibility.md). Запуск всех 56 автотестов:
```sh
python3 -m unittest discover -s tests -v
```

Если проект оказался полезен — поставьте **Star** ⭐! Лицензия: [MIT](../../LICENSE).
