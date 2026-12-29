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

> 어제 프런트엔드 담당자가 Claude Code에서 결제 화면을 완성했습니다. 오늘은 Codex에서 “그 버튼을 조금 더 파랗게 해 줘”라고 합니다.

빌리는 이전 담당자와 파일을 찾아 새 변경을 완료된 작업에 연결합니다. 관련 기록이 없는 간단한 일은 직접 처리합니다. 답장이 없으면 평가는 미확인으로 남습니다.

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

## 프로젝트에서 시작하기

SQLite를 지원하는 Python 3.9 이상을 사용하세요. 이 저장소에서 데모를 실행하고 Ctrl+C로 종료한 뒤 대상 프로젝트로 이동하세요. 외부 패키지, 계정, 추가 API 키가 필요 없습니다.

```sh
python3 billy ui --demo
```

**업그레이드 전에 이전 버전을 종료하고 `.billy/` 폴더 전체를 백업하세요. 자동 스냅샷은 SQLite만 포함합니다. 이전 버전은 새 데이터베이스에 쓸 수 없습니다.** [↗](../../docs/DATA.md)

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang ko &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

## 자주 쓰는 명령 여섯 가지

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | 빌리로 시작하거나 기존 팀을 검토합니다. |
| `billy scan` | 기술 스택과 역할 변경을 검토한 후 적용합니다. |
| `billy status` | 팀, 기억, 호스트, 검색 모드를 확인합니다. |
| `billy resume` | 남은 작업, 장애물, 결정과 최근 결과를 확인합니다. |
| `billy ui` | 픽셀 무대에서 역할, 작업, 세션, 기억과 인계를 확인합니다. |
| `billy doctor` | 실행 경로, 버전 충돌, 후크 기록을 진단합니다. |

## 개발 도구 연결

이 저장소에서 첫 명령으로 선택한 도구의 프로젝트 규칙을 설치합니다. 두 번째 명령은 데이터를 남기고 제거합니다. Skill만 설치할 수도 있습니다.

```sh
python3 install.py --project /path/to/your-project --agents codex claude-code
```

```sh
python3 install.py --project /path/to/your-project --uninstall
```

[SKILL.md](../../skills/24-billys/SKILL.md) · [Codex](../../.codex-plugin/plugin.json) · [Claude Code](../../.claude-plugin/plugin.json) · [CLI](../../install.py)

### Codex 플러그인

GitHub에서 처음 설치할 때 사용합니다. `billy-local`이 로컬 폴더를 가리키면 먼저 [소스를 변경하세요](../DATA.md#codex).

```sh
codex plugin marketplace add songyz-623/24-billys --ref main
codex plugin add 24-billys@billy-local
```

이후 업데이트하기 전에 기존 프로세스를 중지하고 프로젝트 데이터 전체를 백업하세요.

```sh
codex plugin marketplace upgrade billy-local
codex plugin list -m billy-local --json
```

새 세션에서 `billy doctor`를 실행하세요. 롤백 시 이전 플러그인과 업데이트 전 데이터를 함께 복원하세요.

## 이어지는 정보

간단한 일에는 짧은 브리핑을 사용하고 도구가 지원하면 독립 세션을 엽니다. 프로젝트 기록을 공유하며 원본 대화 열람은 호스트에 따라 다릅니다. 스냅샷과 역할 카드는 공유 전에 확인하세요.

## 검증과 한계

합성 기록으로 측정했습니다. 작은 작업에서는 문맥이 더 길어질 수 있습니다. 실제 비용과 장기 이용률은 아직 확인되지 않았습니다.

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[예시](../../docs/WALKTHROUGH.md) · [명령](../../skills/24-billys/references/commands.md) · [이전과 개인정보](../../docs/DATA.md) · [호환성](../../docs/compatibility.md) · [검증 결과](../../docs/ACCEPTANCE.md) · [로드맵](../../docs/ROADMAP.md) · [기여](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
