<div align="center">

# 24 Billys

**모든 AI 코딩 에이전트를 컨텍스트가 완벽히 격리된 자율 진화형 전문가 팀으로 — 외부 서버 없음, 의존성 제로, 추가 API 키 없음.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/의존성-제로%20(Python%20표준%20%2B%20SQLite)-2ea44f.svg)](#왜-24-billys인가)
[![Tests: 56 Passing](https://img.shields.io/badge/테스트-56개%20통과-2ea44f.svg)](#호환성-및-테스트)
[![Agents](https://img.shields.io/badge/지원%20에이전트-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Cursor%20%7C%20Trae%20%7C%20OpenCode%20%7C%20Kimi%20%7C%20Hermes-6f42c1.svg)](../compatibility.md)

[English](../../README.md) | [简体中文](./README.zh-CN.md) | [繁體中文](./README.zh-TW.md) | [日本語](./README.ja.md) | **한국어** | [Español](./README.es.md) | [Türkçe](./README.tr.md) | [Русский](./README.ru.md) | [Tiếng Việt](./README.vi.md)

</div>

---

『빌리 밀리건의 24개의 인격』에서 영감을 받은 **24 Billys**는 모든 프로젝트에 기본 오케스트레이터 페르소나 **「Billy(빌리)」**를 부여합니다. 작업 요구에 따라 디자이너, PM, 아키텍트, 엔지니어, QA, 세일즈/그로스 등 전문 역할을 동적으로 분화하고, 각 전문가를 **독립된 서브에이전트 컨텍스트("The Spot")**에서 실행하며, **구조화된 핸드오프·요약 메모리(SQLite)·자체 생성 스킬**로 팀을 성장시킵니다.

---

## 30초 빠른 설치 및 업데이트

**요구 사항:** macOS / Linux / Windows, **Python 3.9+** (`pip install`, Docker, MCP 서버, 추가 API 키 모두 불필요).

```sh
# 범용 Agent Skill 원라인 설치 (Antigravity / Claude Code / Codex / OpenCode / Cursor / Trae / Kimi / Hermes 지원)
npx skills add songyz-623/24-billys

# 제자리 업데이트 (.billy/ 내 역할 카드·메모리·핸드오프 데이터는 절대 손상되지 않습니다)
npx skills update 24-billys -p      # 프로젝트 범위
npx skills update 24-billys -g      # 글로벌 범위

# Claude Code / Codex 플러그인 마켓플레이스 (자동 세션 Hooks 포함)
claude plugin marketplace add songyz-623/24-billys && claude plugin install 24-billys
codex plugin marketplace add songyz-623/24-billys && codex plugin add 24-billys@billy-local

# 상주 규칙 및 독립 CLI (~/.local/bin/billy) 설치
python3 install.py --project "/path/to/your-project" --agents all
python3 install.py --global-hosts all --install-cli
```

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
| **인프라 부담** | MCP / Docker / 벡터 DB 필요 | **제로.** 순수 Python 표준 라이브러리 + 단일 `.db` 파일. |

---

## 전체 명령어 레퍼런스

모든 명령어는 `--json`을 지원하며 역할 이름 또는 ID(`role_...`)로 지정할 수 있습니다. 전체 JSON 스키마는 [commands.md](../../skills/24-billys/references/commands.md)를 참고하세요.

* **핵심 워크플로우**: `billy init`, `billy status`, `billy config`, `billy route --task "..."`, `billy brief <역할> --task "..."`, `billy finish <역할> --task "..." --outcome "..." [--to ...] [--deliverable ...] [--risk ...] [--remember ...] [--sid ...]`, `billy dashboard --out-html .billy/dashboard.html`, `billy migrate-v1`
* **역할 관리 (`persona`)**: `list` / `show` / `create` / `edit` / `personality` / `rename` / `learn` / `sleep` / `wake` / `merge` / `delete-preview` / `delete` / `export` / `import`
* **요약 메모리 (`memory`)**: `add` / `search` / `list` / `share` / `supersede` / `consolidate` / `forget`
* **핸드오프·스킬·세션**: `handoff list|show|create|accept|done|cancel`, `skill scan|search|acquire|bind|unbind|draft|drafts|promote`, `session skip|show|joint`

---

## 호환성 및 테스트

전체 호스트 지원 표는 [docs/compatibility.md](../compatibility.md)에서 확인할 수 있습니다. 56개 자동 테스트 실행:
```sh
python3 -m unittest discover -s tests -v
```

도움이 되셨다면 **Star** ⭐ 부탁드립니다! 라이선스: [MIT](../../LICENSE).
