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

> Ayer el especialista de frontend entregó la pantalla de pago en Claude Code. Hoy abres Codex y pides «Dale a ese botón un tono un poco más azul».

Billy busca al responsable y el archivo. La modificación queda vinculada a la entrega anterior. Sin antecedentes, Billy puede resolver el cambio directamente. El silencio deja la valoración pendiente.

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

## Pruébalo en tu proyecto

Usa Python 3.9 o superior con SQLite. Ejecuta la demo desde este repositorio, sal con Ctrl+C y entra en tu proyecto. El núcleo funciona sin paquetes externos, cuenta ni claves de API adicionales.

```sh
python3 billy ui --demo
```

**Antes de actualizar, detén las versiones anteriores y copia todo el directorio `.billy/`. La copia automática solo incluye SQLite. Las versiones anteriores no pueden escribir en la nueva base de datos.** [↗](../../docs/DATA.md)

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang es &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

## Seis comandos habituales

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | Empieza con Billy o revisa el equipo actual. |
| `billy scan` | Revisa tecnologías y roles antes de aplicar una propuesta. |
| `billy status` | Comprueba el equipo, la memoria, el entorno y la búsqueda. |
| `billy resume` | Recupera tareas, bloqueos, decisiones y entregas recientes. |
| `billy ui` | Explora roles, tareas, sesiones, memoria y traspasos en el escenario pixelado. |
| `billy doctor` | Detecta rutas, versiones incompatibles y actividad de los hooks. |

## Conecta tu asistente

Desde este repositorio, la primera orden instala las reglas para los asistentes elegidos. La segunda las elimina y conserva los datos. También puedes instalar la Skill por separado.

```sh
python3 install.py --project /path/to/your-project --agents codex claude-code
```

```sh
python3 install.py --project /path/to/your-project --uninstall
```

[SKILL.md](../../skills/24-billys/SKILL.md) · [Codex](../../.codex-plugin/plugin.json) · [Claude Code](../../.claude-plugin/plugin.json) · [CLI](../../install.py)

### Complemento de Codex

Primera instalación desde GitHub. Si `billy-local` apunta a una carpeta local, [cambia el origen](../DATA.md#codex) primero.

```sh
codex plugin marketplace add songyz-623/24-billys --ref main
codex plugin add 24-billys@billy-local
```

Antes de actualizar, detén los procesos anteriores y haz una copia completa de los datos del proyecto.

```sh
codex plugin marketplace upgrade billy-local
codex plugin list -m billy-local --json
```

Ejecuta `billy doctor` en una sesión nueva. Para volver atrás, restaura el complemento anterior junto con los datos previos a la actualización.

## Qué se conserva

Usa informes breves para cambios pequeños y sesiones independientes cuando el asistente lo permita. Los registros del proyecto se comparten entre herramientas. El acceso a las conversaciones originales depende del asistente. Revisa las capturas y fichas de roles antes de compartirlas.

## Pruebas y límites

Las mediciones usan historiales sintéticos. En tareas pequeñas el contexto puede crecer. El coste real y la retención a largo plazo siguen sin medirse.

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[Ejemplo](../../docs/WALKTHROUGH.md) · [Comandos](../../skills/24-billys/references/commands.md) · [Migración y privacidad](../../docs/DATA.md) · [Compatibilidad](../../docs/compatibility.md) · [Validación](../../docs/ACCEPTANCE.md) · [Plan](../../docs/ROADMAP.md) · [Contribuir](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
