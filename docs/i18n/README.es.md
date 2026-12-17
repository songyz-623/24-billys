<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys Banner" width="100%" />

# 24 Billys

**Convierte cualquier agente de programación con IA en un equipo de especialistas autoevolutivo y con contexto aislado — sin servidores externos, sin dependencias y sin claves API adicionales.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/Dependencias-Cero%20(Stdlib%20%2B%20SQLite)-2ea44f.svg)](#por-qué-24-billys)
[![Tests: 72 Passing](https://img.shields.io/badge/Pruebas-72%20aprobadas-2ea44f.svg)](#compatibilidad-y-pruebas)
[![Agents](https://img.shields.io/badge/Agentes-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](../compatibility.md)

[English](../../README.md) | [简体中文](./README.zh-CN.md) | [繁體中文](./README.zh-TW.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | **Español** | [Türkçe](./README.tr.md) | [Русский](./README.ru.md) | [Tiếng Việt](./README.vi.md)

</div>

---

Inspirado en *Las veinticuatro caras de Billy Milligan*, **24 Billys** asigna a cada proyecto un orquestador predeterminado — **Billy** — que divide dinámicamente roles especializados (Diseñador, PM, Arquitecto, Frontend, Backend, QA, Ventas/Growth, Auditor de Seguridad o cualquier profesión personalizada) según lo exija el trabajo real, coloca a cada especialista en **"El Foco" (The Spot)** dentro de un **Subagente con contexto aislado** y los coordina mediante **traspasos estructurados (handoffs), memoria resumida en SQLite y habilidades autogeneradas**.

> **Deja de mezclar estética UI, migraciones de base de datos, listas de QA y textos comerciales en un único chat contaminado.**
> Un proyecto. Un equipo que evoluciona. Contexto limpio para cada especialista. Compatible con los principales agentes de IA.


---

## Visualizador Spotlight en Vivo (`billy ui`)

Impulsado solo por la biblioteca estándar de Python (sin npm, React ni CDN): observa The Spot, handoffs entre agentes y aislamiento RBAC en tiempo real.

<p align="center">
  <img src="../../assets/spotlight-demo.gif" alt="24 Billys Live Spotlight Visualizer" width="100%" />
</p>

```sh
./billy ui --demo   # Interactive multi-host walkthrough (isolated sandbox)
billy ui            # Single-port multi-project Hub (http://127.0.0.1:9871/<project>)
billy ui --stop     # Stop the background Spotlight UI Hub
```

---

## Instalación y Actualización en 30 Segundos

**Requisitos:** macOS / Linux / Windows con **Python 3.9+** (sin `pip install`, sin Docker, sin servidor MCP y sin claves API extra).

### 1. Skill Universal (Recomendado — Una Línea para Todos los Agentes)
```sh
# Instalar en tu proyecto (añade -g para instalación global)
npx skills add songyz-623/24-billys

# Listar skills disponibles antes de instalar
npx skills add songyz-623/24-billys --list

# Actualizar sin perder datos (nunca toca roles, memorias ni handoffs en .billy/)
npx skills update 24-billys -p      # ámbito de proyecto
npx skills update 24-billys -g      # ámbito global

# Desinstalar
npx skills remove 24-billys
```

### 2. Marketplaces Nativos (Incluye Hooks Automáticos de Sesión)
```sh
# Claude Code
claude plugin marketplace add songyz-623/24-billys && claude plugin install 24-billys && claude plugin update 24-billys

# OpenAI Codex
codex plugin marketplace add songyz-623/24-billys && codex plugin add 24-billys@billy-local
```

### 3. Instalador de Proyecto y CLI Independiente (`install.py`)
```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys

python3 install.py --project "/path/to/your-project" --agents all
python3 install.py --global-hosts all --install-cli
```

---

## Cómo Funciona (Arquitectura "El Foco / The Spot")

```mermaid
flowchart TD
    U[Tu Solicitud] --> B["Billy (Enrutador de Sesión Principal / Guardián)"]
    B -->|"1. billy route"| CLI["billy CLI (Motor Local sin Dependencias)"]
    CLI <--> DB[(".billy/billy.db\nSQLite WAL + FTS5")]
    CLI <--> CARDS[".billy/roles/*.md & .billy/skills/"]
    B -->|"Tarea rápida"| DIRECT[Billy lo resuelve directamente]
    B -->|"Trabajo especializado: billy brief"| SUB["Subagente Nuevo y Aislado ('El Foco')\nFicha de Rol + Límites + Skills Vinculados\n+ Memorias Relevantes + Handoff Entrante"]
    SUB -->|"Ejecución en paralelo o en cadena"| OUT[Diseño / Prototipo / Código / Pruebas / Plan GTM]
    SUB -->|"3. billy finish"| CLI
    CLI -->|"Handoff Atómico + Memoria Resumida + ID de Sesión"| DB
    SUB -->|"Resultado conciso"| B
    B -->|"Resumen integrado / siguiente relevo"| U
```

### Ejemplo Real
1. Pides: *"Crea una app de calendario con recordatorios: diseño limpio y prototipo interactivo."*
2. **Billy** ejecuta `route`, propone dividir un **Diseñador** (con trasfondo, habilidades, límites `Do`/`Don't` y criterio estético) y lanza un Subagente aislado.
3. En medio del flujo pides: *"Suma desde ya a un genio de Ventas/Growth para que conozca el producto desde el primer día."*
4. **Billy** crea **Ventas**, prepara **briefings paralelos en El Foco** para **Diseñador** y **Ventas**, y los ejecuta simultáneamente en contextos separados: Diseñador se enfoca en UX sin ruido comercial; Ventas lee el documento de diseño y aporta propuesta de valor y adquisición temprana sin contaminación de CSS.
5. Cada rol cierra con `billy finish`, guardando un **Handoff estructurado**, **memorias destiladas** y el **ID real de conversación del host**.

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

## Puntos Destacados

* **Fichas Markdown editables + SQLite WAL/FTS5**: Roles legibles en `.billy/roles/<Rol>.md` y estado dinámico en `.billy/billy.db`.
* **Cerebro compartido entre IDEs**: Cambia libremente entre Antigravity, Claude Code, Codex, Cursor, Trae, OpenCode, Kimi, Hermes y CLI sobre el mismo proyecto.
* **Guardia de nombres profesionales**: Evita crear roles desechables con nombres de tareas; preserva IDs al renombrar.
* **Fusión y portabilidad entre proyectos**: `persona merge` fusiona roles solapados; `persona export/import` lleva especialistas maduros (solo memorias `portable`, cero secretos del proyecto) a nuevos repositorios.
* **Skills autogenerados y Dashboard HTML**: `skill draft` → `skill promote` y `billy dashboard --out-html .billy/dashboard.html`.
* **Migración automática sin pérdida desde v1**: `init` e `install.py` importan automáticamente datos v1 previos.

---

## Referencia Completa de Comandos

Todos los comandos aceptan `--json` y permiten indicar roles por nombre o ID (`role_...`). Esquema JSON completo: [commands.md](../../skills/24-billys/references/commands.md).

### Flujo Principal
| Comando | Descripción |
| :--- | :--- |
| `billy init [--mode project\|global] [--split-mode ask\|auto] [--style pragmatic\|balanced\|immersive] [--no-migrate]` | Inicializa `.billy/` (migra datos v1 automáticamente) |
| `billy status` / `billy config [...]` | Estado del equipo / editar configuración |
| `billy route --task "<tarea>"` | Enrutamiento local sin coste LLM y propuesta de división |
| `billy brief <rol> --task "<tarea>" [--handoff <id>] [--budget 2500]` | Genera briefing aislado de 6 secciones para Subagente |
| `billy finish <rol> --task "..." --outcome "..." [--to ...] [--deliverable ...] [--decision ...] [--risk ...] [--next-action ...] [--remember ...] [--remember-shared ...] [--learn ...] [--complete-handoff <id>] [--sid ...] [--turn ...]` | Cierre atómico: handoff, memorias resumidas e ID de sesión |
| `billy dashboard [--out-md <ruta>] [--out-html <ruta>]` / `billy migrate-v1` | Exportar tablero del equipo / migración manual v1 |

<details>
<summary><strong>Ciclo de vida de roles (<code>billy persona ...</code> — 13 comandos)</strong></summary>

* `list` / `show <rol>` / `create <profesión> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]`
* `edit <rol> [...]` / `personality <rol> "..."` / `rename <rol> <nueva_profesión>` / `learn <rol> "<método>"`
* `sleep <rol>` / `wake <rol>` / `merge <origen> <destino>` / `delete-preview <rol>` / `delete <rol> [--keep-shared id]`
* `export <rol> [--dest ...]` / `import <nombre_o_ruta> [--as ...]`

</details>

<details>
<summary><strong>Memoria, Handoffs, Skills y Sesiones (26 comandos)</strong></summary>

* **Memoria (`memory`)**: `add` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **Traspasos (`handoff`)**: `list` / `show` / `create` / `accept` / `done` / `cancel`
* **Skills (`skill`)**: `scan` / `search` / `acquire` / `bind` / `unbind` / `draft` / `drafts` / `promote`
* **Sesiones (`session`)**: `skip <sid> <turn>` / `show <sid>` / `joint <rol1> <rol2>`

</details>

---

## Estructura del Proyecto (`.billy/`)

```text
.billy/
├── billy.db                 # Base SQLite unificada (WAL + FTS5: memorias, handoffs, sesiones, eventos)
├── config.json              # Configuración del proyecto
├── roles/                   # Fichas Markdown editables por rol
├── skills/                  # Skills autogenerados del proyecto (_drafts/ para borradores)
├── skill-data/              # Snapshots SHA256 de skills externos y pruebas de verificación
└── runtime/                 # Runtime local sin dependencias instalado por install.py
```

---

## Compatibilidad y Pruebas

Matriz completa en [docs/compatibility.md](../compatibility.md). Ejecutar las 56 pruebas automatizadas:
```sh
python3 -m unittest discover -s tests -v
```

Si te resulta útil, ¡deja una **Star** ⭐! Licencia: [MIT](../../LICENSE).

---

## Comunidad

* **Únete a Discord**: [![Join Discord](https://img.shields.io/badge/Discord-Unirse-5865F2?logo=discord&logoColor=white)](https://discord.gg/X2KjFsBKq)
