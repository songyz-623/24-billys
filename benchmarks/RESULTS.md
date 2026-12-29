# 24 Billys Reproducible Benchmark Results

- **Environment**: Python `3.9.6` on `Darwin` (`arm64`)
- **Dependencies**: Zero third-party packages (Python stdlib + SQLite WAL/FTS5 only)
These are character-based prompt estimates. They exclude coordination, full transcripts, caching, retries and model usage. Actual cost is unknown.

- **Reproduce locally**: `python3 benchmarks/run_benchmark.py`

## 1. Context Token Savings (20-Turn Multi-Role Relay)

Simulates 4 specialists (`Designer`, `Architect`, `Engineer`, `QA`) collaborating across 20 rounds (assuming ~1,400 raw working tokens/turn in a single-window baseline, plus 1 private + 1 public distilled memory and 1 structured handoff per turn).

| Turn | Active Role | Single-Window Carryover | Flat All-Memory Dump | **24 Billys (`brief`)** | Saved vs. Single-Window | Saved vs. Flat Dump |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: |
| #1 | Designer | 462 tok | 462 tok | **221 tok** | **52.2%** | **52.2%** |
| #5 | Designer | 6,062 tok | 951 tok | **606 tok** | **90.0%** | **36.3%** |
| #10 | Architect | 13,064 tok | 1,568 tok | **731 tok** | **94.4%** | **53.4%** |
| #20 | QA | 27,068 tok | 2,820 tok | **776 tok** | **97.1%** | **72.5%** |
| **20-Turn Total** | **4-Role Team** | **275,295 tok** | **32,720 tok** | **13,489 tok** | **95.1%** | **58.8%** |

## 2. Cross-Role Private Memory Isolation & Scaling (20 -> 200 Memories)

Measures how `billy brief` scales for `Engineer` as total project memories grow (67% private across 4 roles, 33% team-public):

| Total Memories | Other Roles' Private Notes | Cross-Role Leakage | RBAC Isolation | Flat Dump Tokens | **24 Billys Brief** | Token Reduction |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 20 | 10 | 0 | **100.0%** | 570 tok | **607 tok** | **-6.5%** |
| 60 | 30 | 0 | **100.0%** | 1,716 tok | **740 tok** | **56.9%** |
| 120 | 60 | 0 | **100.0%** | 3,441 tok | **741 tok** | **78.5%** |
| 200 | 100 | 0 | **100.0%** | 5,755 tok | **741 tok** | **87.1%** |

## 3. Local Engine Overhead (20 Iterations, Zero LLM Calls)

| Operation | Median Latency | p95 Latency | LLM Tokens Used |
| :--- | ---: | ---: | ---: |
| `workflow.route` | **0.67 ms** | 3.53 ms | **0** |
| `workflow.brief` | **1.8 ms** | 2.12 ms | **0** |
| `workflow.finish` | **0.84 ms** | 0.98 ms | **0** |
| `workflow.abort` | **0.21 ms** | 0.43 ms | **0** |
| `project.scan (repo)` (108 files) | **2.37 ms** | 4.39 ms | **0** |
