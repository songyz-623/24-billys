<div align="center">

<img src="../../assets/banner.jpg" alt="24 Billys" width="100%" />

# 24 Billys

**Switch your AI. Keep your team.**

[![CI](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml/badge.svg)](https://github.com/songyz-623/24-billys/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![MIT](https://img.shields.io/badge/License-MIT-blue.svg)](../../LICENSE)

[English](../../README.md) · [简体中文](../../docs/i18n/README.zh-CN.md) · [繁體中文](../../docs/i18n/README.zh-TW.md) · **日本語** · [한국어](../../docs/i18n/README.ko.md) · [Español](../../docs/i18n/README.es.md) · [Türkçe](../../docs/i18n/README.tr.md) · [Русский](../../docs/i18n/README.ru.md) · [Tiếng Việt](../../docs/i18n/README.vi.md)

</div>

24 Billys はプロジェクトの AI チームを手元の Markdown と SQLite に保存します。開発ツールを替えても、担当者、ファイル、判断の理由、残った作業を確認できます。

> 昨日、フロントエンド担当が Claude Code で決済画面を完成。今日は Codex で「あのボタン、もう少し青くして」。

ビリーは前回の担当者とファイルを探し、完了した仕事に今回の変更を紐づけます。履歴がなければ小さな変更は自分で処理します。返信がない場合、評価は未確認のままです。

[![Spotlight](../../assets/spotlight-demo.gif)](../../docs/SPOTLIGHT.md)

## プロジェクトで試す

SQLite 対応の Python 3.9 以降を使います。このリポジトリでデモを試し、Ctrl+C で終了して対象のディレクトリに移動します。外部パッケージ、アカウント、追加の API キーは不要です。

```sh
python3 billy ui --demo
```

**更新前に旧版を停止し、`.billy/` ディレクトリ全体をバックアップしてください。自動バックアップの対象は SQLite のみです。旧版は新しいデータベースに書き込めません。** [↗](../../docs/DATA.md)

```sh
BILLY="$PWD/billy"
cd /path/to/your-project &&
  python3 "$BILLY" doctor &&
  python3 "$BILLY" init --lang ja &&
  python3 "$BILLY" resume &&
  python3 "$BILLY" ui
```

## 基本の六つのコマンド

| CLI | 24 Billys 3.0 |
|---|---|
| `billy init` | ビリーで始めるか、既存のチームを確認。 |
| `billy scan` | 技術構成と候補を確認してから変更を適用。 |
| `billy status` | チーム、記憶、ホスト、検索方式を確認。 |
| `billy resume` | 未完了の作業、障害、決定、最近の成果を確認。 |
| `billy ui` | ピクセルの舞台で担当者、タスク、セッション、記憶、引き継ぎを表示。 |
| `billy doctor` | 実行パス、バージョン、フックを診断。 |

## 開発ツールと連携する

このリポジトリで一行目を実行すると指定したツールに設定を追加します。二行目でデータを残して削除できます。Skill 単体でも利用できます。

```sh
python3 install.py --project /path/to/your-project --agents codex claude-code
```

```sh
python3 install.py --project /path/to/your-project --uninstall
```

[SKILL.md](../../skills/24-billys/SKILL.md) · [Codex](../../.codex-plugin/plugin.json) · [Claude Code](../../.claude-plugin/plugin.json) · [CLI](../../install.py)

### Codex プラグイン

GitHub から初めてインストールする場合は以下を実行します。`billy-local` がローカルフォルダーを指す場合は、先に[参照先を変更](../DATA.md#codex)してください。

```sh
codex plugin marketplace add songyz-623/24-billys --ref main
codex plugin add 24-billys@billy-local
```

更新前に旧プロセスを停止し、プロジェクトのデータ全体をバックアップします。

```sh
codex plugin marketplace upgrade billy-local
codex plugin list -m billy-local --json
```

新しいセッションで `billy doctor` を実行します。元に戻す場合は、旧プラグインと更新前のデータを一緒に復元してください。

## 引き継げるもの

小さな作業には短い指示を使い、対応ツールでは独立セッションも使えます。プロジェクトの記録は共有されます。元の会話の閲覧はツールに依存します。スナップショットや役割カードは共有前に確認してください。

## 検証と制限

ベンチマークには合成履歴を使用しています。小さな修正では文脈が増える場合があります。実際の料金や継続率は未検証です。

[Spotlight](../../docs/SPOTLIGHT.md) · [Benchmark](../../benchmarks/RESULTS.md) · [Scale](../../benchmarks/SCALE.md) · [Changelog](../../CHANGELOG.md)

[実例](../../docs/WALKTHROUGH.md) · [コマンド](../../skills/24-billys/references/commands.md) · [移行とプライバシー](../../docs/DATA.md) · [互換性](../../docs/compatibility.md) · [検証結果](../../docs/ACCEPTANCE.md) · [ロードマップ](../../docs/ROADMAP.md) · [貢献](../../CONTRIBUTING.md)

[Discord](https://discord.gg/X2KjFsBKq) · [Issues](https://github.com/songyz-623/24-billys/issues) · [MIT](../../LICENSE)
