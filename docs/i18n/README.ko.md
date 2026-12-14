<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys Banner" width="100%" />

# 24 Billys

**모든 AI 코딩 에이전트를 컨텍스트가 완벽히 격리된 자율 진화형 전문가 팀으로 — 외부 서버 없음, 의존성 제로, 추가 API 키 없음.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/의존성-제로%20(Python%20표준%20%2B%20SQLite)-2ea44f.svg)](#왜-24-billys인가)
[![Tests: 63 Passing](https://img.shields.io/badge/테스트-56개%20통과-2ea44f.svg)](#호환성-및-테스트)
[![Agents](https://img.shields.io/badge/지원%20에이전트-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](../compatibility.md)

[English](../../README.md) | [简体中文](./README.zh-CN.md) | [繁體中文](./README.zh-TW.md) | [日本語](./README.ja.md) | **한국어** | [Español](./README.es.md) | [Türkçe](./README.tr.md) | [Русский](./README.ru.md) | [Tiếng Việt](./README.vi.md)

</div>

---

『빌리 밀리건의 24개의 인격』에서 영감을 받은 **24 Billys**는 모든 프로젝트에 기본 오케스트레이터 페르소나 **「Billy(빌리)」**를 부여합니다. 작업 요구에 따라 디자이너, PM, 아키텍트, 프론트엔드, 백엔드, QA, 세일즈/그로스, 보안 감사 등 전문 역할을 동적으로 분화하고, 각 전문가를 **독립된 서브에이전트 컨텍스트("스포트라이트 / The Spot")**에서 실행하며, **구조화된 핸드오프·요약 메모리(SQLite)·자체 생성 스킬**로 팀을 성장시킵니다.

> **UI 디자인, DB 마이그레이션, QA 체크리스트, 마케팅 카피를 하나의 오염된 채팅창에 몰아넣지 마세요.**
> 프로젝트당 하나의 진화하는 팀. 모든 전문가에게 깨끗한 컨텍스트. 모든 주요 AI 에이전트 간 완벽한 공유.


---

## 라이브 스포트라이트 비주얼라이저 (`billy ui`)

Python 표준 라이브러리만으로(npm·React·CDN 불필요) 스포트라이트 페르소나, 핸드오프 빔, RBAC 메모리 격리를 실시간으로 확인하세요.

<p align="center">
  <img src="../../assets/spotlight-demo.gif" alt="24 Billys Live Spotlight Visualizer" width="100%" />
</p>

```sh
./billy ui --demo   # Interactive multi-host walkthrough (isolated sandbox)
billy ui            # Single-port multi-project Hub (http://127.0.0.1:9871/<project>)
billy ui --stop     # Stop the background Spotlight UI Hub
```

---

## 30초 빠른 설치 및 업데이트

**요구 사항:** macOS / Linux / Windows, **Python 3.9+** (`pip install`, Docker, MCP 서버, 추가 API 키 모두 불필요).

### 1. 범용 Agent Skill 원라인 설치 (추천)
**Google Antigravity, Claude Code, OpenAI Codex, OpenCode, Cursor, Trae, Kimi Code CLI, Hermes Agent, Gemini CLI** 등 지원:

```sh
# 프로젝트에 설치 (-g 추가 시 글로벌 설치)
npx skills add songyz-623/24-billys

# 설치 전 목록 확인
npx skills add songyz-623/24-billys --list

# 제자리 업데이트 (.billy/ 내 역할·메모리·핸드오프는 절대 손상되지 않습니다)
npx skills update 24-billys -p      # 프로젝트 범위
npx skills update 24-billys -g      # 글로벌 범위

# 제거
npx skills remove 24-billys
```

### 2. 플러그인 마켓플레이스 (자동 세션 Hooks 포함)
* **Claude Code:**
  ```sh
  claude plugin marketplace add songyz-623/24-billys
  claude plugin install 24-billys
  claude plugin update 24-billys
  ```
* **OpenAI Codex:**
  ```sh
  codex plugin marketplace add songyz-623/24-billys
  codex plugin add 24-billys@billy-local
  ```

### 3. `install.py` 상주 규칙 및 독립 CLI 설치
```sh
git clone https://github.com/songyz-623/24-billys.git
cd 24-billys

# 대상 프로젝트에 모든 지원 호스트 설치 (재실행 시 안전한 업데이트)
python3 install.py --project "/path/to/your-project" --agents all

# 전체 호스트 글로벌 Skill + 독립 CLI (~/.local/bin/billy) 설치
python3 install.py --global-hosts all --install-cli
```

---

## 동작 원리 ("스포트라이트" 아키텍처)

```mermaid
flowchart TD
    U[사용자 요청] --> B["Billy (메인 세션 라우터 / 게이트키퍼)"]
    B -->|"1. billy route"| CLI["billy CLI (의존성 제로 로컬 엔진)"]
    CLI <--> DB[(".billy/billy.db\nSQLite WAL + FTS5")]
    CLI <--> CARDS[".billy/roles/*.md & .billy/skills/"]
    B -->|"간단한 잡무"| DIRECT[Billy가 직접 처리]
    B -->|"전문 작업: billy brief"| SUB["독립된 새 서브에이전트 ('스포트라이트')\n역할 카드 + 책임 경계 + 전용 스킬\n+ 관련 요약 메모리 + 인수인계서"]
    SUB -->|"병렬 또는 순차 릴레이 실행"| OUT[설계서 / 프로토타입 / 코드 / 테스트 / GTM 전략]
    SUB -->|"3. billy finish"| CLI
    CLI -->|"핸드오프 + 요약 메모리 + 세션 ID 원자적 저장"| DB
    SUB -->|"핵심 결과 반환"| B
    B -->|"최종 보고 / 다음 역할로 인계"| U
```

### 실제 활용 예시
1. 요청: *"캘린더 일정 알림 앱을 만들고 싶어. 깔끔한 설계와 인터랙티브 프로토타입을 만들어줘."*
2. **Billy**가 `route`를 실행하고 **디자이너** 역할(배경, 역량, 담당/비담당 경계, 미적 취향 포함)을 분화해 독립 서브에이전트로 파견합니다.
3. 작업 도중 추가 요청: *"제품 초기부터 이해할 수 있게 그로스 감각이 뛰어난 세일즈 천재도 합류시켜줘."*
4. **Billy**는 즉시 **세일즈** 역할을 생성하고 디자이너와 세일즈 각각에게 **병렬 스포트라이트 브리핑**을 제공해 동시 실행합니다 — 디자이너는 마케팅 잡음 없이 UX에 집중하고, 세일즈는 설계 문서를 바탕으로 핵심 셀링 포인트와 초기 확산 전략을 도출합니다.
5. 각 역할은 완료 시 `billy finish`로 **구조화된 핸드오프**, **요약 메모리**, **실제 호스트 세션 ID**를 저장합니다.

---

## 왜 24 Billys인가?

| 기능 | 기존 정적 프롬프트 / 단일 에이전트 | **24 Billys (v2)** |
| :--- | :--- | :--- |
| **팀 구성** | 첫날부터 고정 역할 15개 주입 | **Billy**로 시작해 프로젝트 필요에 따라 전문가를 동적 제안·분화 (`ask` / `auto`) |
| **컨텍스트 격리** | UI·DB·QA·마케팅이 한 대화창에 혼재 | **서브에이전트 완전 격리** + 토큰 예산 6단 `brief` + **구조화 핸드오프** |
| **메모리 아키텍처** | 전체 채팅 복사 또는 평면 Markdown | 단일 **SQLite (WAL + FTS5)**: 핵심 요약 + 호스트 `session_id` 포인터 + 다중 키워드 가중 검색 |
| **보안 및 정리** | 권한 분리 없음·오래된 규칙 누적 | 3단계 RBAC (`private`/`shared`/`public`) + `BILLY_READER` 차단 + `supersede` 체인 + `consolidate` 압축 + `session skip` 롤백 |
| **성격 진화** | 단순 말투 흉내 | **근거 기반 진화**: 실제 의견 충돌과 타협(`decisions`)을 기록하고 `role.reflect`로 판단 기준 축적 |
| **스킬 생태계** | 수동 복사 붙여넣기 | **멀티 호스트 스캔** + OSS 라이선스·SHA256 스냅샷 검증 + 이중 트라이얼 + **프로젝트 스킬 자체 생성 (`draft` → `promote`)** |
| **멀티 호스트 공유** | IDE 변경 시 기억 단절 | 같은 프로젝트면 모든 주요 에이전트에서 동일한 `.billy/` 팀과 메모리 공유 |
| **인프라 부담** | MCP / Docker / 벡터 DB 필요 | **제로.** 순수 Python 3.9+ 표준 라이브러리 + 단일 `.db` 파일. |

---

## 핵심 하이라이트

* **사람이 읽는 역할 카드 + 견고한 로컬 DB**: 역할은 `.billy/roles/<역할>.md`로 직접 편집 가능하며, 동적 메모리·핸드오프·세션 추적은 `.billy/billy.db`(WAL + FTS5)가 관리합니다.
* **멀티 호스트 공유 브레인**: Antigravity, Claude Code, Codex, Cursor, Trae, OpenCode, Kimi, Hermes, CLI 사이를 오가도 항상 동일한 팀과 기억을 공유합니다.
* **직업명 가드**: 일회성 작업명 역할 난립을 방지하고 안정적인 직무명으로 정리(ID 유지 이름 변경 지원).
* **페르소나 병합 및 타 프로젝트 이식**: `persona merge`로 중복 역할을 무손실 병합하고, `persona export/import`로 프로젝트 기밀을 제외한 범용 취향 메모리만 새 프로젝트로 가져갈 수 있습니다.
* **자체 생성 프로젝트 스킬**: 반복 워크플로우를 `skill draft`로 작성하고 검토 후 `skill promote`로 정식 바인딩합니다.
* **내장 HTML 팀 대시보드**: `billy dashboard --out-html .billy/dashboard.html` 한 줄로 독립 HTML 대시보드 생성.
* **v1 무손실 자동 마이그레이션**: 기존 v1 데이터를 `init` / `install.py` 실행 시 자동 이전.

---

## 전체 명령어 레퍼런스

모든 명령어는 `--json`을 지원하며 역할 이름 또는 ID(`role_...`)로 지정할 수 있습니다. 전체 JSON 스키마: [commands.md](../../skills/24-billys/references/commands.md).

### 핵심 워크플로우
| 명령어 | 설명 |
| :--- | :--- |
| `billy init [--mode project\|global] [--split-mode ask\|auto] [--style pragmatic\|balanced\|immersive] [--no-migrate]` | 프로젝트 `.billy/` 초기화 (v1 자동 마이그레이션) |
| `billy status` / `billy config [...]` | 상태 확인 / 프로젝트 설정 변경 |
| `billy route --task "<작업>"` | 로컬 라우팅: 기존 역할 매칭 점수 및 신규 분화 제안 |
| `billy brief <역할> --task "<작업>" [--handoff <ID>] [--budget 2500]` | 토큰 예산 제어 6단 서브에이전트 브리핑 생성 |
| `billy finish <역할> --task "..." --outcome "..." [--to ...] [--deliverable ...] [--decision ...] [--risk ...] [--next-action ...] [--remember ...] [--remember-shared ...] [--learn ...] [--complete-handoff <ID>] [--sid ...] [--turn ...]` | 핸드오프·요약 메모리·세션 ID 원자적 저장 |
| `billy dashboard [--out-md <경로>] [--out-html <경로>]` / `billy migrate-v1` | 팀 대시보드 출력 / 수동 v1 마이그레이션 |

<details>
<summary><strong>역할 관리 명령어 (<code>billy persona ...</code> 총 13개)</strong></summary>

* `list` / `show <역할>` / `create <직업> [--background ...] [--ability ...] [--do ...] [--dont ...] [--personality ...] [--trigger ...] [--model-hint ...] [--origin-sid ...]`
* `edit <역할> [...]` / `personality <역할> "..."` / `rename <역할> <새직업>` / `learn <역할> "<방법>"`
* `sleep <역할>` / `wake <역할>` / `merge <원본> <대상>` / `delete-preview <역할>` / `delete <역할> [--keep-shared ID]`
* `export <역할> [--dest ...]` / `import <이름또는경로> [--as ...]`

</details>

<details>
<summary><strong>메모리·핸드오프·스킬·세션 명령어 (총 26개)</strong></summary>

* **메모리 (`memory`)**: `add` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **핸드오프 (`handoff`)**: `list` / `show` / `create` / `accept` / `done` / `cancel`
* **스킬 (`skill`)**: `scan` / `search` / `acquire` / `bind` / `unbind` / `draft` / `drafts` / `promote`
* **세션 (`session`)**: `skip <sid> <turn>` / `show <sid>` / `joint <역할1> <역할2>`

</details>

---

## 프로젝트 구조 (`.billy/`)

```text
.billy/
├── billy.db                 # 통합 SQLite DB (WAL + FTS5: 메모리, 핸드오프, 세션, 이벤트)
├── config.json              # 프로젝트 설정 (split_mode, style, brief_budget_tokens, max_active_roles)
├── roles/                   # 직접 편집 가능한 Markdown 역할 카드
├── skills/                  # 자체 생성 프로젝트 스킬 (_drafts/ 는 미승인 초안)
├── skill-data/              # SHA256 검증된 외부 스킬 스냅샷 및 트라이얼 기록
└── runtime/                 # install.py 로 설치되는 의존성 제로 로컬 런타임
```

---

## 호환성 및 테스트

전체 호스트 지원 표는 [docs/compatibility.md](../compatibility.md)를 참고하세요. 56개 자동 테스트 실행:
```sh
python3 -m unittest discover -s tests -v
```

도움이 되셨다면 **Star** ⭐ 부탁드립니다! 라이선스: [MIT](../../LICENSE).

---

## 커뮤니티

* **Discord 참여하기**: [![Join Discord](https://img.shields.io/badge/Discord-커뮤니티%20참여-5865F2?logo=discord&logoColor=white)](https://discord.gg/X2KjFsBKq)
