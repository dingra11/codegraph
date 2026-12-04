# Architecture: Repository intelligence workspace

Python AST parsing, SQLite graph, hybrid lexical retrieval and optional LLM evidence synthesis.

```text
Local repository → file hash checks → AST → SQLite symbols + edges
Question → BM25 + hashed-vector ranking → RRF + graph expansion
         → cited source excerpts → optional LLM → browser
```

## Implementation boundaries

| Module | Responsibility |
|---|---|
| `backend/app.py` | Registry, indexing and query APIs |
| `backend/engine.py` | AST extraction, incremental indexing and retrieval |
| `demo_repo/` | Tiny authentication fixture |
| `tests/test_index.py`, `tests/test_api.py` | Index, deletion, graph and retrieval tests |

The browser consumes the same APIs as programmatic clients. It does not simulate backend results. State specific to the dashboard (selected tab, filters, session log) lives in the browser; durable or authoritative state remains in the service. Native JavaScript keeps dependencies small and avoids a separate build server. See the README for consistency, security and scaling limitations.
