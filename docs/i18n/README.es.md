<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys" width="100%" />

# 24 Billys

**Switch your AI. Keep your team.**

[![CI](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml/badge.svg)](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)

[English](../../README.md) · [简体中文](../../docs/i18n/README.zh-CN.md) · [繁體中文](../../docs/i18n/README.zh-TW.md) · [日本語](../../docs/i18n/README.ja.md) · [한국어](../../docs/i18n/README.ko.md) · **Español** · [Türkçe](../../docs/i18n/README.tr.md) · [Русский](../../docs/i18n/README.ru.md) · [Tiếng Việt](../../docs/i18n/README.vi.md)

</div>

24 Billys guarda el equipo de IA de cada proyecto en archivos Markdown y una base SQLite locales. Al cambiar de herramienta puedes recuperar responsables, archivos, decisiones y trabajo pendiente.

> Ayer el equipo de frontend entregó la página de pago. Hoy abres el proyecto en otro editor y pides «Dale a ese botón un tono un poco más azul».

Billy busca al responsable y el archivo. La modificación queda vinculada a la entrega anterior. Sin antecedentes, Billy puede resolver el cambio directamente. El silencio deja la valoración pendiente.

[Skill](#skill) · [Reglas del proyecto](#project) · [CLI](#terminal) · [Complementos nativos](#plugins) · [Actualizar o quitar](#upgrade) · [Escenario de píxeles](#stage) · [Guía de comandos](#commands)

[Claude Code](#project) · [Cursor](#project) · [Gemini CLI](#project) · [GitHub Copilot](#project) · [Google Antigravity](#project) · [Hermes Agent](#project) · [Kimi Code CLI](#project) · [OpenAI Codex](#project) · [OpenCode](#project) · [Trae](#project) · [CLI](#terminal)

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

<a id="start"></a>

## Elige cómo empezar

Basta con una opción. Instala la Skill para llamar a Billy cuando quieras o añade reglas al proyecto para que tu asistente las lea. También puedes trabajar solo con la terminal.

**macOS · Linux · Windows** · Python 3.9+ · SQLite

**Antes de actualizar, detén las versiones anteriores y copia todo el directorio `.billy/`. La copia automática solo incluye SQLite. Las versiones anteriores no pueden escribir en la nueva base de datos.** [↗](../../docs/DATA.md)

<a id="skill"></a>

### Agent Skills

Con Node.js, ejecuta esto en tu proyecto y elige tus herramientas. Para la instalación manual, copia la carpeta [skills/24-billys/](../../skills/24-billys/) completa al directorio de habilidades de tu herramienta.

```sh
npx skills add songyz-623/24-billys --list
npx skills add songyz-623/24-billys --skill 24-billys
```

Añade `-g` para instalar la Skill a nivel de usuario.

<a id="project"></a>

### Reglas del proyecto

Ejecuta el instalador desde este repositorio. Sustituye `all` por uno o más nombres de la tabla separados por espacios. Las rutas parten de la raíz del proyecto de destino.

```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys
python3 install.py --project "/path/to/your-project" --agents all
```

| Herramienta | install.py | Reglas del proyecto | Skill / CLI |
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

Ejecuta los ejemplos desde el repositorio. Para varias herramientas, escribe sus nombres tras un solo `--agents`.

```sh
python3 install.py --project "/path/to/your-project" --agents cursor gemini opencode
```

<a id="terminal"></a>

### CLI · Probar la demo

Usa Python 3.9 o superior con SQLite. Ejecuta la demo desde este repositorio, sal con Ctrl+C y entra en tu proyecto. El núcleo funciona sin paquetes externos, cuenta ni claves de API adicionales.

```sh
python3 billy ui --demo
```

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang es &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

<details>
<summary><strong>Skill global y lanzador de terminal</strong></summary>

Usa `--global-hosts` para herramientas con directorio global de habilidades. El lanzador apunta a este repositorio. Consérvalo y añade `~/.local/bin` al PATH.

```sh
python3 install.py --install-cli
```

```sh
python3 install.py --global-hosts all
```

</details>

<a id="plugins"></a>

### Complementos nativos

Elige el catálogo de tu herramienta. Reinicia la aplicación y ejecuta `billy doctor` en una sesión nueva para comprobar si se han recibido eventos de los hooks.

| Herramienta | Instalar | Actualizar |
| --- | --- | --- |
| [Claude Code](../../.claude-plugin/marketplace.json)<br>[24-billys](../../.claude-plugin/plugin.json) | `claude plugin marketplace add songyz-623/24-billys`<br>`claude plugin install 24-billys@24-billys` | `claude plugin marketplace update 24-billys`<br>`claude plugin update 24-billys@24-billys` |
| [OpenAI Codex](../../.agents/plugins/marketplace.json)<br>[billy-local](../DATA.md#codex) | `codex plugin marketplace add songyz-623/24-billys --ref main`<br>`codex plugin add 24-billys@billy-local` | `codex plugin marketplace upgrade billy-local`<br>`codex plugin list -m billy-local --json` |

<a id="upgrade"></a>

### Actualizar o quitar

Con `install.py`, actualiza el repositorio y repite la instalación. Quitar las reglas conserva los datos del equipo. Para actualizar una Skill global usa `-g` en lugar de `-p`.

Ejecuta `billy doctor` en una sesión nueva. Para volver atrás, restaura el complemento anterior junto con los datos previos a la actualización.

| Herramienta | Actualizar | Quitar |
| --- | --- | --- |
| Agent Skills | `npx skills update 24-billys -p`<br>`npx skills update 24-billys -g` | `npx skills remove 24-billys`<br>`npx skills remove 24-billys -g` |
| Reglas del proyecto | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --project "/path/to/your-project" --uninstall` |
| Skill global y lanzador de terminal | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --global-hosts all --uninstall`<br>`python3 install.py --install-cli --uninstall` |
| Claude Code | [↑](#plugins) | `claude plugin uninstall 24-billys@24-billys --keep-data` |
| OpenAI Codex | [↑](#plugins) | `codex plugin remove 24-billys@billy-local` |

<a id="stage"></a>

## Escenario de píxeles · `billy ui`

| Escenario de píxeles | Sesiones y subagentes |
| --- | --- |
| ![Escenario de píxeles](../../assets/spotlight-ui.png) | ![Sesiones y subagentes](../../assets/spotlight-subagents.png) |
| Pulsa un personaje para ver su trabajo. Abre una tarea para revisar pruebas, traspasos y el comando para retomarla. El foco puede estar apagado mientras la tarea espera aprobación. | Busca por herramienta, rol, archivo o ID de sesión. Si se verifica el origen local, puedes consultar el diálogo y las sesiones secundarias. El HTML sin conexión puede incluir notas privadas. |

`http://127.0.0.1:9871/<project>` · `billy ui --stop` · [Spotlight](../SPOTLIGHT.md)

[Nuestro equipo](../TEAM.md) · [Fichas de roles](../../.billy/roles/)

<a id="workflow"></a>

## Cómo reparte Billy el trabajo

El nombre se inspira en *The Minds of Billy Milligan*. Empiezas con Billy. Si se repite un tipo de trabajo, puede proponer especialistas con sus propias responsabilidades, métodos y recuerdos.

**Tras la instalación, abre tu proyecto y prueba a pedirle esto a Billy**

> Revisa quién hizo la página de pago, qué archivos tocó y qué queda por verificar. Propón cualquier rol nuevo antes de crearlo.

Revisa la propuesta con `billy scan` y elige los roles. Al cambiar de nombre conservan su ID. Antes de exportar puedes ver qué métodos y preferencias pasarán a otro proyecto.

En un prototipo de calendario, diseño recibe las restricciones de interacción y marketing las decisiones del producto y el público previsto. El traspaso incluye el archivo, las notificaciones por definir y el siguiente paso.

```mermaid
flowchart TD
    U["Petición"] --> B["Billy · route"]
    B --> D["Edición directa"]
    B --> O["Responsable anterior"]
    B --> P["Proponer un rol"]
    O --> R["brief · light / continue / isolated"]
    P --> R
    R --> F["Verificar y entregar · finish"]
    F --> DB[(".billy/ · SQLite + Markdown")]
    DB --> C["resume"]
    C --> B
```

Retoma una tarea pausada con el mismo ID. Vincula las modificaciones posteriores a la entrega original. Las verificaciones obligatorias requieren pruebas. Entrega, aprobación y valoración se registran por separado.

Guarda una decisión para ti (`private`), para personas concretas (`shared`) o para todo el equipo (`public`). Revisa su origen antes de corregirla. Convierte métodos probados en borradores de Skills y asígnalos después de revisarlos.

## Qué se conserva

Usa informes breves para cambios pequeños y sesiones independientes cuando el asistente lo permita. Los registros del proyecto se comparten entre herramientas. El acceso a las conversaciones originales depende del asistente. Revisa las capturas y fichas de roles antes de compartirlas.

<a id="commands"></a>

## Guía de comandos

En los ejemplos, `billy` es el lanzador de terminal. Si solo tienes la Skill o el complemento, pide al asistente que ejecute el script incluido. La instalación de proyecto también incluye un script local.

`billy` · `python3 /path/to/24-billys/billy` · `python3 .billy/runtime/scripts/billy_cli.py`

### Seis comandos habituales

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | Empieza con Billy o revisa el equipo actual. |
| `billy scan` | Revisa tecnologías y roles antes de aplicar una propuesta. |
| `billy status` | Comprueba el equipo, la memoria, el entorno y la búsqueda. |
| `billy resume` | Recupera tareas, bloqueos, decisiones y entregas recientes. |
| `billy ui` | Explora roles, tareas, sesiones, memoria y traspasos en el escenario pixelado. |
| `billy doctor` | Detecta rutas, versiones incompatibles y actividad de los hooks. |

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

* `list` / `show <rol>` / `create <profesión> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]`
* `edit <rol> [...]` / `personality <rol> "..."` / `rename <rol> <nueva_profesión>` / `learn <rol> "<método>"`
* `sleep <rol>` / `wake <rol>` / `merge <origen> <destino>` / `delete-preview <rol>` / `delete <rol> [--keep-shared id]`
* `export <rol> [--preview] [--include-memory ID] [--dest ...]` / `import <nombre_o_ruta> [--as ...]`

</details>

<details>
<summary><strong>billy memory · handoff · skill · session</strong></summary>

* **Memoria (`memory`)**: `add` / `explain` / `correct` / `freeze` / `adopt` / `candidates` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **Traspasos (`handoff`)**: `list` / `show` / `create` / `accept` / `done` / `cancel`
* **Skills (`skill`)**: `scan` / `search` / `acquire` / `bind` / `unbind` / `draft` / `drafts` / `promote`
* **Sesiones (`session`)**: `list` / `skip <sid> <turn>` / `show <sid>` / `joint <rol1> <rol2>`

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

## Archivos del proyecto

```text
.billy/
├── billy.db                 # Base SQLite unificada (WAL + FTS5: memorias, handoffs, sesiones, eventos)
├── config.json              # Configuración del proyecto
├── roles/                   # Fichas Markdown editables por rol
├── skills/                  # Skills autogenerados del proyecto (_drafts/ para borradores)
├── skill-data/              # Snapshots SHA256 de skills externos y pruebas de verificación
├── backups/                 # SQLite
└── runtime/                 # Runtime local sin dependencias instalado por install.py
```

## Pruebas y límites

Las mediciones usan historiales sintéticos. En tareas pequeñas el contexto puede crecer. El coste real y la retención a largo plazo siguen sin medirse.

<details>
<summary><strong>Ejecutar pruebas</strong></summary>

```sh
python3 -m unittest discover -s tests -v
python3 benchmarks/quality.py
```

[install.py · Herramienta](../../tests/test_portability_v3.py) · [Claude Code](../../.claude-plugin/marketplace.json) · [Codex CLI](../../tools/check_codex_upgrade.py)

</details>

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[Ejemplo](../../docs/WALKTHROUGH.md) · [Comandos](../../skills/24-billys/references/commands.md) · [Migración y privacidad](../../docs/DATA.md) · [Compatibilidad](../../docs/compatibility.md) · [Validación](../../docs/ACCEPTANCE.md) · [Plan](../../docs/ROADMAP.md) · [Contribuir](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
