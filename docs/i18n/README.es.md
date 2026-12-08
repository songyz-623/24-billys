<div align="center">

# 24 Billys

**Convierte cualquier agente de programación con IA en un equipo de especialistas autoevolutivo y con contexto aislado — sin servidores externos, sin dependencias y sin claves API adicionales.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/Dependencias-Cero%20(Stdlib%20%2B%20SQLite)-2ea44f.svg)](#por-qué-24-billys)
[![Tests: 56 Passing](https://img.shields.io/badge/Pruebas-56%20aprobadas-2ea44f.svg)](#compatibilidad-y-pruebas)
[![Agents](https://img.shields.io/badge/Agentes-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](../compatibility.md)

[English](../../README.md) | [简体中文](./README.zh-CN.md) | [繁體中文](./README.zh-TW.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | **Español** | [Türkçe](./README.tr.md) | [Русский](./README.ru.md) | [Tiếng Việt](./README.vi.md)

</div>

---

Inspirado en *Las veinticuatro caras de Billy Milligan*, **24 Billys** asigna a cada proyecto un orquestador predeterminado — **Billy** — que divide dinámicamente roles especializados (Diseñador, PM, Arquitecto, Backend, QA, Ventas/Growth, Auditor de Seguridad o cualquier profesión personalizada) según lo exija el trabajo real, coloca a cada especialista en **"El Foco" (The Spot)** dentro de un **Subagente con contexto aislado** y los coordina mediante **traspasos estructurados (handoffs), memoria resumida en SQLite y habilidades autogeneradas**.

---

## Instalación y Actualización en 30 Segundos

**Requisitos:** macOS / Linux / Windows con **Python 3.9+** (sin `pip install`, sin Docker, sin servidor MCP y sin claves API extra).

```sh
# Instalación universal en una sola línea (Antigravity / Claude Code / Codex / OpenCode / Cursor / Trae / Kimi / Hermes)
npx skills add songyz-623/24-billys

# Actualización segura (nunca sobrescribe roles, memorias ni handoffs en .billy/)
npx skills update 24-billys -p      # ámbito de proyecto
npx skills update 24-billys -g      # ámbito global

# Marketplaces nativos (con Hooks automáticos de sesión)
claude plugin marketplace add songyz-623/24-billys && claude plugin install 24-billys
codex plugin marketplace add songyz-623/24-billys && codex plugin add 24-billys@billy-local

# Instalador de reglas persistentes y CLI independiente (~/.local/bin/billy)
python3 install.py --project "/path/to/your-project" --agents all
python3 install.py --global-hosts all --install-cli
```

---

## ¿Por qué 24 Billys?

| Capacidad | Packs de Prompts Estáticos / Agente Único | **24 Billys (v2)** |
| :--- | :--- | :--- |
| **Formación del equipo** | Inyecta 15 roles fijos desde el día 1 | Empieza con **Billy** y propone/divide especialistas bajo demanda (`ask` / `auto`) |
| **Aislamiento de contexto** | UI, BD, QA y marketing saturan el mismo chat | **Aislamiento real por Subagente** + `brief` con presupuesto de tokens + **Handoff Packets** |
| **Memoria** | Historiales gigantes o Markdown plano | **SQLite (WAL + FTS5)** en un solo archivo: resúmenes destilados + puntero `session_id` + búsqueda ponderada multitérmino |
| **Privacidad e higiene** | Todos ven todo; reglas obsoletas contaminan | RBAC de 3 niveles (`private`/`shared`/`public`) + `BILLY_READER` + cadenas `supersede` + `consolidate` + reversión `session skip` |
| **Personalidad** | Frases repetitivas superficiales | **Evolución basada en evidencia**: registra desacuerdos reales (`decisions`) y madura criterios con `role.reflect` |
| **Ecosistema de Skills** | Copiar y pegar manual | **Escaneo multi-host** + verificación de licencia OSS y SHA256 + pruebas duales + **skills propios autogenerados (`draft` → `promote`)** |
| **Portabilidad multi-IDE** | Datos aislados por herramienta | **Un único equipo `.billy/` compartido** entre Antigravity, Claude Code, Codex, Cursor, Trae, OpenCode, Kimi, Hermes y CLI |
| **Infraestructura** | MCP / Docker / BD vectorial | **Cero.** Solo Python 3.9+ stdlib y un archivo `.db`. |

---

## Referencia Completa de Comandos

Todos los comandos aceptan `--json` y permiten indicar roles por nombre o ID (`role_...`). Esquema JSON completo: [commands.md](../../skills/24-billys/references/commands.md).

* **Flujo principal**: `billy init`, `billy status`, `billy config`, `billy route --task "..."`, `billy brief <rol> --task "..."`, `billy finish <rol> --task "..." --outcome "..." [--to ...] [--deliverable ...] [--risk ...] [--remember ...] [--sid ...]`, `billy dashboard --out-html .billy/dashboard.html`, `billy migrate-v1`
* **Ciclo de vida de roles (`persona`)**: `list` / `show` / `create` / `edit` / `personality` / `rename` / `learn` / `sleep` / `wake` / `merge` / `delete-preview` / `delete` / `export` / `import`
* **Memoria resumida (`memory`)**: `add` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **Traspasos, Skills y Sesiones**: `handoff list|show|create|accept|done|cancel`, `skill scan|search|acquire|bind|unbind|draft|drafts|promote`, `session skip|show|joint`

---

## Compatibilidad y Pruebas

Matriz completa de compatibilidad en [docs/compatibility.md](../compatibility.md). Ejecutar las 56 pruebas automatizadas:
```sh
python3 -m unittest discover -s tests -v
```

Si te resulta útil, ¡deja una **Star** ⭐! Licencia: [MIT](../../LICENSE).
