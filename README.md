# CodeGraph — Repository intelligence workspace

**Local-development engineering project** · v2 · [Architecture](docs/ARCHITECTURE.md) · [Operations](docs/OPERATIONS.md)

Python AST parsing, SQLite graph, hybrid lexical retrieval and optional LLM evidence synthesis.

## Product interface

The dashboard is responsive, uses native HTML/CSS/JavaScript with no frontend build step, and calls live backend endpoints. Visit `http://localhost:8200` after starting the project. Counters are measured locally; no sample metrics are hardcoded.

## Architecture

```text
Local repository → file hash checks → AST → SQLite symbols + edges
Question → BM25 + hashed-vector ranking → RRF + graph expansion
         → cited source excerpts → optional LLM → browser
```

## Repository structure

| Path | Responsibility |
|---|---|
| `backend/app.py` | Registry, indexing and query APIs |
| `backend/engine.py` | AST extraction, incremental indexing and retrieval |
| `demo_repo/` | Tiny authentication fixture |
| `tests/test_index.py`, `tests/test_api.py` | Index, deletion, graph and retrieval tests |
| `frontend/index.html` | Accessible dashboard markup |
| `frontend/assets/style.css` | Project-specific visual system and responsive layout |
| `frontend/assets/app.js` | API client and interactive rendering |
| `docs/` | Architecture, operations and limitations |
| `scripts/` | Local validation helper |
| `Dockerfile`, `compose.yml` | Local container packaging |
| `README.md` | Setup, workflow, limitations |

## Walkthrough

1. Register `.` to index the bundled demo fixture.
2. Search for password authentication and inspect the returned snippets.
3. Open a citation in the source viewer. Explore possible call edges in the graph tab.
4. Set REPO_ROOT to your own trusted repositories and re-index after editing. Remove an index without deleting its source files.

## Configuration

| Variable | Purpose | Default |
|---|---|---|
| `REPO_ROOT` | Allowed local repository root | `demo_repo` |
| `DATA_DIR` | SQLite storage directory | `data` |
| `EMBEDDING_MODEL` | Optional neural embedding model | unset |
| `LLM_URL`, `LLM_MODEL`, `LLM_API_KEY` | Optional trusted generator configuration | unset / inferflow / unset |

## Setup, API usage and implementation limits


Architecture: local repository -> Python AST symbols/imports/possible calls -> SQLite graph + file hash tracking -> BM25 and vector similarity -> reciprocal rank fusion -> one-hop graph expansion -> source citations -> optional LLM. The browser lets you index, search and inspect relationships. Code is parsed, never executed.

```sh
pip install -r requirements.txt
python -m uvicorn app:app --port 8200
# or docker compose up --build
```

Visit http://localhost:8200, click Index / refresh on the bundled fixture, then search for `Where is password authentication implemented?`. `/docs` describes the API. Set `REPO_ROOT=/absolute/path/to/your/repositories` before starting to access other local Python repositories. Register paths relative to this root. Keep the data folder separate from indexed source. Incremental indexing uses SHA-256 file hashes and deletes stale entries. Use `python tests/test_index.py`, `python tests/test_api.py`, `python benchmark.py` (3 labeled fixture questions, not a comprehensive evaluation).

Endpoints: POST /repositories, GET /repositories, POST /repositories/{id}/index, GET /repositories/{id}/graph?symbol=..., POST /query (`repository_id`, `question`, `k`, `generate`), DELETE /repositories/{id}, GET /health. Synchronous indexing; no job queue.

Optional: `pip install -r requirements-semantic.txt`; set `EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2` and restart. This uses neural embeddings and FAISS in-memory exact search; embeddings are recomputed for each query, not a persisted vector store. Default hashed token vectors are lexical features, not learned semantic embeddings. To export a namespace to a running Neo4j database, set `NEO4J_PASSWORD` and run `python export_neo4j.py data/<repository-id>.db --namespace my-repo`. This replaces the exported namespace only. SQLite remains the primary graph. For optional generated answers configure `LLM_URL`, `LLM_MODEL`, `LLM_API_KEY` and select the checkbox. LLM output is not independently verified; inspect cited snippets. Repository contents may contain secrets; filename filters are heuristic and not a security guarantee. Only use trusted repositories and a trusted LLM endpoint.

Limitations: Python only (stdlib AST, not Tree-sitter); no React build, remote Git cloning, repository access isolation, background jobs or production-scale search. Call edges are explicitly marked possible rather than definitive resolution. Graph resolution is name-based, and the index is bounded to 1000 Python files of up to 256 KB each. This is a single-user local tool.


## Engineering validation

Run `./scripts/check.sh` from this directory after installing the documented dependencies. From the full suite, `scripts/test_browser.py` exercises actual dashboard interactions against running services; use disposable local data. See the suite's TEST_REPORT.md for verified configurations. Do not present optional external integrations as tested until you run them yourself.
