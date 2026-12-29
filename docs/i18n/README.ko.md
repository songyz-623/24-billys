<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys" width="100%" />

# 24 Billys

**Switch your AI. Keep your team.**

[![CI](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml/badge.svg)](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)

[English](../../README.md) · [简体中文](../../docs/i18n/README.zh-CN.md) · [繁體中文](../../docs/i18n/README.zh-TW.md) · [日本語](../../docs/i18n/README.ja.md) · **한국어** · [Español](../../docs/i18n/README.es.md) · [Türkçe](../../docs/i18n/README.tr.md) · [Русский](../../docs/i18n/README.ru.md) · [Tiếng Việt](../../docs/i18n/README.vi.md)

</div>

24 Billys는 프로젝트의 AI 팀을 로컬 Markdown과 SQLite에 보관합니다. 개발 도구를 바꿔도 담당자, 파일, 결정 사항과 남은 작업을 찾을 수 있습니다.

> 어제 프런트엔드 담당자가 결제 화면을 완성했습니다. 오늘 다른 편집기에서 같은 프로젝트를 열고 “그 버튼을 조금 더 파랗게 해 줘”라고 요청합니다.

빌리는 이전 담당자와 파일을 찾아 새 변경을 완료된 작업에 연결합니다. 관련 기록이 없는 간단한 일은 직접 처리합니다. 답장이 없으면 평가는 미확인으로 남습니다.

[Skill](#skill) · [프로젝트 규칙](#project) · [CLI](#terminal) · [기본 플러그인](#plugins) · [업데이트와 제거](#upgrade) · [픽셀 무대](#stage) · [명령어 모음](#commands)

[Claude Code](#project) · [Cursor](#project) · [Gemini CLI](#project) · [GitHub Copilot](#project) · [Google Antigravity](#project) · [Hermes Agent](#project) · [Kimi Code CLI](#project) · [OpenAI Codex](#project) · [OpenCode](#project) · [Trae](#project) · [CLI](#terminal)

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

<a id="start"></a>

## 사용 방식 선택

한 가지 방식만 선택하면 됩니다. 필요할 때만 호출하려면 Skill을, 도구가 협업 규칙을 읽도록 하려면 프로젝트 설치를 선택하세요. 터미널만으로도 쓸 수 있습니다.

**macOS · Linux · Windows** · Python 3.9+ · SQLite

**업그레이드 전에 이전 버전을 종료하고 `.billy/` 폴더 전체를 백업하세요. 자동 스냅샷은 SQLite만 포함합니다. 이전 버전은 새 데이터베이스에 쓸 수 없습니다.** [↗](../../docs/DATA.md)

<a id="skill"></a>

### Agent Skills

Node.js가 있으면 대상 프로젝트에서 다음 명령을 실행하고 도구를 선택하세요. 직접 설치하려면 [skills/24-billys/](../../skills/24-billys/) 폴더 전체를 도구의 스킬 디렉터리에 복사하세요.

```sh
npx skills add songyz-623/24-billys --list
npx skills add songyz-623/24-billys --skill 24-billys
```

전역 설치 시 `-g`를 추가하세요.

<a id="project"></a>

### 프로젝트 규칙

이 저장소에서 실행하세요. `all` 대신 아래 인수를 공백으로 구분해 필요한 도구만 지정할 수 있습니다. 경로는 대상 프로젝트 기준입니다.

```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys
python3 install.py --project "/path/to/your-project" --agents all
```

| 도구 | install.py | 프로젝트 규칙 파일 | Skill / CLI |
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

소스 폴더에서 실행하세요. 여러 도구를 한 번의 `--agents`로 지정할 수 있습니다.

```sh
python3 install.py --project "/path/to/your-project" --agents cursor gemini opencode
```

<a id="terminal"></a>

### CLI · 데모 체험

SQLite를 지원하는 Python 3.9 이상을 사용하세요. 이 저장소에서 데모를 실행하고 Ctrl+C로 종료한 뒤 대상 프로젝트로 이동하세요. 외부 패키지, 계정, 추가 API 키가 필요 없습니다.

```sh
python3 billy ui --demo
```

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang ko &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

<details>
<summary><strong>전역 Skill과 CLI</strong></summary>

전역 스킬 디렉터리가 있는 도구에는 `--global-hosts`를 사용하세요. 실행기가 이 저장소를 참조하므로 소스를 유지하고 `~/.local/bin`을 PATH에 추가하세요.

```sh
python3 install.py --install-cli
```

```sh
python3 install.py --global-hosts all
```

</details>

<a id="plugins"></a>

### 기본 플러그인

사용하는 도구의 마켓플레이스를 선택하세요. 재시작 후 새 세션에서 `billy doctor`를 실행해 Hook 이벤트가 실제로 발생했는지 확인하세요.

| 도구 | 설치 | 업데이트 |
| --- | --- | --- |
| [Claude Code](../../.claude-plugin/marketplace.json)<br>[24-billys](../../.claude-plugin/plugin.json) | `claude plugin marketplace add songyz-623/24-billys`<br>`claude plugin install 24-billys@24-billys` | `claude plugin marketplace update 24-billys`<br>`claude plugin update 24-billys@24-billys` |
| [OpenAI Codex](../../.agents/plugins/marketplace.json)<br>[billy-local](../DATA.md#codex) | `codex plugin marketplace add songyz-623/24-billys --ref main`<br>`codex plugin add 24-billys@billy-local` | `codex plugin marketplace upgrade billy-local`<br>`codex plugin list -m billy-local --json` |

<a id="upgrade"></a>

### 업데이트와 제거

`install.py`로 설치했다면 저장소를 업데이트하고 같은 명령을 다시 실행하세요. 규칙을 제거해도 팀 데이터는 유지됩니다. 전역 Skill은 `-p` 대신 `-g`로 업데이트하세요.

새 세션에서 `billy doctor`를 실행하세요. 롤백 시 이전 플러그인과 업데이트 전 데이터를 함께 복원하세요.

| 도구 | 업데이트 | 제거 |
| --- | --- | --- |
| Agent Skills | `npx skills update 24-billys -p`<br>`npx skills update 24-billys -g` | `npx skills remove 24-billys`<br>`npx skills remove 24-billys -g` |
| 프로젝트 규칙 | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --project "/path/to/your-project" --uninstall` |
| 전역 Skill과 CLI | `git pull --ff-only` → [`install.py`](#project) | `python3 install.py --global-hosts all --uninstall`<br>`python3 install.py --install-cli --uninstall` |
| Claude Code | [↑](#plugins) | `claude plugin uninstall 24-billys@24-billys --keep-data` |
| OpenAI Codex | [↑](#plugins) | `codex plugin remove 24-billys@billy-local` |

<a id="stage"></a>

## 픽셀 무대 · `billy ui`

| 픽셀 무대 | 세션과 하위 에이전트 |
| --- | --- |
| ![픽셀 무대](../../assets/spotlight-ui.png) | ![세션과 하위 에이전트](../../assets/spotlight-subagents.png) |
| 캐릭터를 클릭해 업무를 확인하고 작업을 열어 검증 결과와 인수인계를 보거나 재개 명령을 복사하세요. 조명이 꺼진 상태에서도 승인을 기다릴 수 있습니다. | 도구, 역할, 파일, 세션 ID로 검색하세요. 로컬 출처를 확인할 수 있으면 원문과 하위 세션도 볼 수 있습니다. 오프라인 HTML에는 비공개 메모가 포함될 수 있습니다. |

`http://127.0.0.1:9871/<project>` · `billy ui --stop` · [Spotlight](../SPOTLIGHT.md)

[개발팀](../TEAM.md) · [역할 카드](../../.billy/roles/)

<a id="workflow"></a>

## Billy의 업무 분담

이름은 《빌리 밀리건》에서 영감을 얻었습니다. 새 프로젝트는 Billy 한 명으로 시작합니다. 비슷한 일이 반복되면 각자의 책임 범위와 작업 방식, 기억을 가진 전문가를 제안합니다.

**설치 후 프로젝트를 열고 Billy에게 요청해 보세요**

> 결제 화면을 마지막으로 작업한 담당자와 수정한 파일, 아직 확인할 항목을 알려 줘. 새 역할이 필요하면 먼저 제안해 줘.

`billy scan`으로 제안을 검토한 뒤 필요한 역할을 선택하세요. 이름을 바꿔도 ID가 유지됩니다. 내보내기 전에 다른 프로젝트로 가져갈 방법과 설정을 확인할 수 있습니다.

달력 시제품을 만들 때 디자이너에게는 조작 방식의 제약을, 홍보 담당자에게는 대상 사용자와 제품 결정을 전달합니다. 시제품 파일, 미정인 알림 방식, 다음 확인 사항을 인계할 수 있습니다.

```mermaid
flowchart TD
    U["요청"] --> B["Billy · route"]
    B --> D["바로 처리"]
    B --> O["기존 담당자"]
    B --> P["역할 제안"]
    O --> R["brief · light / continue / isolated"]
    P --> R
    R --> F["검증과 인계 · finish"]
    F --> DB[(".billy/ · SQLite + Markdown")]
    DB --> C["resume"]
    C --> B
```

일시 중지한 작업은 같은 ID로 재개합니다. 납품 후 수정은 원본에 연결한 새 작업으로 남깁니다. 검증이 필수라면 근거를 기록합니다. 납품과 승인, 평가는 따로 관리합니다.

결정은 개인용(`private`), 지정 멤버용(`shared`), 팀 전체용(`public`)으로 저장합니다. 수정 전 출처를 확인하고, 반복 검증된 방법은 Skill 초안으로 만들어 검토 후 역할에 연결하세요.

## 이어지는 정보

간단한 일에는 짧은 브리핑을 사용하고 도구가 지원하면 독립 세션을 엽니다. 프로젝트 기록을 공유하며 원본 대화 열람은 호스트에 따라 다릅니다. 스냅샷과 역할 카드는 공유 전에 확인하세요.

<a id="commands"></a>

## 명령어 모음

예시의 `billy`는 독립 실행 명령입니다. Skill이나 플러그인만 설치했다면 AI에게 포함된 스크립트를 실행해 달라고 하세요. 프로젝트 설치 시 로컬 스크립트도 사용할 수 있습니다.

`billy` · `python3 /path/to/24-billys/billy` · `python3 .billy/runtime/scripts/billy_cli.py`

### 자주 쓰는 명령 여섯 가지

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | 빌리로 시작하거나 기존 팀을 검토합니다. |
| `billy scan` | 기술 스택과 역할 변경을 검토한 후 적용합니다. |
| `billy status` | 팀, 기억, 호스트, 검색 모드를 확인합니다. |
| `billy resume` | 남은 작업, 장애물, 결정과 최근 결과를 확인합니다. |
| `billy ui` | 픽셀 무대에서 역할, 작업, 세션, 기억과 인계를 확인합니다. |
| `billy doctor` | 실행 경로, 버전 충돌, 후크 기록을 진단합니다. |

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

* `list` / `show <역할>` / `create <직업> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]`
* `edit <역할> [...]` / `personality <역할> "..."` / `rename <역할> <새직업>` / `learn <역할> "<방법>"`
* `sleep <역할>` / `wake <역할>` / `merge <원본> <대상>` / `delete-preview <역할>` / `delete <역할> [--keep-shared ID]`
* `export <역할> [--preview] [--include-memory ID] [--dest ...]` / `import <이름또는경로> [--as ...]`

</details>

<details>
<summary><strong>billy memory · handoff · skill · session</strong></summary>

* **메모리 (`memory`)**: `add` / `explain` / `correct` / `freeze` / `adopt` / `candidates` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **핸드오프 (`handoff`)**: `list` / `show` / `create` / `accept` / `done` / `cancel`
* **스킬 (`skill`)**: `scan` / `search` / `acquire` / `bind` / `unbind` / `draft` / `drafts` / `promote`
* **세션 (`session`)**: `list` / `skip <sid> <turn>` / `show <sid>` / `joint <역할1> <역할2>`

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

## 프로젝트 파일

```text
.billy/
├── billy.db                 # 통합 SQLite DB (WAL + FTS5: 메모리, 핸드오프, 세션, 이벤트)
├── config.json              # 프로젝트 설정 (split_mode, style, brief_budget_tokens, max_active_roles)
├── roles/                   # 직접 편집 가능한 Markdown 역할 카드
├── skills/                  # 자체 생성 프로젝트 스킬 (_drafts/ 는 미승인 초안)
├── skill-data/              # SHA256 검증된 외부 스킬 스냅샷 및 트라이얼 기록
├── backups/                 # SQLite
└── runtime/                 # install.py 로 설치되는 의존성 제로 로컬 런타임
```

## 검증과 한계

합성 기록으로 측정했습니다. 작은 작업에서는 문맥이 더 길어질 수 있습니다. 실제 비용과 장기 이용률은 아직 확인되지 않았습니다.

<details>
<summary><strong>테스트 실행</strong></summary>

```sh
python3 -m unittest discover -s tests -v
python3 benchmarks/quality.py
```

[install.py · 도구](../../tests/test_portability_v3.py) · [Claude Code](../../.claude-plugin/marketplace.json) · [Codex CLI](../../tools/check_codex_upgrade.py)

</details>

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[예시](../../docs/WALKTHROUGH.md) · [명령](../../skills/24-billys/references/commands.md) · [이전과 개인정보](../../docs/DATA.md) · [호환성](../../docs/compatibility.md) · [검증 결과](../../docs/ACCEPTANCE.md) · [로드맵](../../docs/ROADMAP.md) · [기여](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
