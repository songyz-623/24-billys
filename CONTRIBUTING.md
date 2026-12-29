# Contributing to 24 Billys

Use a temporary project and a separate HOME for manual tests. A checkout may contain a real team. Keep the core offline, standard-library only and usable when SQLite lacks FTS5. Include a small failing scenario with each behavior change. Avoid recording personal paths, raw conversations, user databases or real session IDs.

## Run locally

```sh
python3 -B -m unittest discover -s tests -v
python3 benchmarks/quality.py
python3 benchmarks/run_benchmark.py --json
python3 benchmarks/validate_scale.py
python3 tools/release.py
```

The UI suite needs a loopback socket. The upgrade test uses the local Git tag `v2.4.2` and reports a skip if it is missing. The [roadmap](docs/ROADMAP.md) describes the scenarios and what the measurements mean. For UI changes check the live stage, demo and standalone HTML. For schema changes test preflight, idempotent upgrades, restore and refusal by an old writer.

## Release checklist

1. Set `VERSION` in `skills/24-billys/scripts/version.py`. Run `python3 tools/release.py --sync` and inspect the three manifests.
2. Update the changelog, all nine README files, compatibility matrix, migration guide and acceptance report. Run `python3 tools/release.py --tag v3.0.0` with the proposed tag. The CI badge reflects the workflow instead of a hand-edited test count.
3. Run the checks in a clean checkout with tags, inspect skipped tests, and review the staged file list for private data. Publish measurements with the workload, platform and limitations.
4. Push the reviewed branch when authorized. Require the [CI matrix](.github/workflows/ci.yml) to pass before tagging. Create an annotated matching tag on that commit only after release approval. Check tag CI and use the corresponding changelog section for release notes.
