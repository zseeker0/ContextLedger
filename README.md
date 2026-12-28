<div align="center">

# ContextLedger

### Git for AI memory.

**A local-first, human-editable memory layer for AI agents.**

Capture knowledge once. Keep it searchable, explainable, versionable, and available across sessions and assistants.

[![Tests](https://github.com/zseeker0/ContextLedger/actions/workflows/tests.yml/badge.svg)](https://github.com/zseeker0/ContextLedger/actions/workflows/tests.yml)
[![CodeQL](https://github.com/zseeker0/ContextLedger/actions/workflows/codeql.yml/badge.svg)](https://github.com/zseeker0/ContextLedger/actions/workflows/codeql.yml)
[![Lint](https://github.com/zseeker0/ContextLedger/actions/workflows/lint.yml/badge.svg)](https://github.com/zseeker0/ContextLedger/actions/workflows/lint.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-GPL--3.0-22c55e)

[Quickstart](docs/quickstart.md) · [Architecture](docs/architecture.md) · [API](docs/api.md) · [Contributing](CONTRIBUTING.md)

</div>

---

## Your AI should remember the work.

AI sessions lose context. Decisions get buried in chats, project notes become stale, and agents can retrieve information without showing where it came from.

**ContextLedger gives your agents a durable memory layer you can inspect and control.**

- **Yours by default:** knowledge stays in a local Markdown vault.
- **Readable and editable:** no opaque, proprietary memory format.
- **Connected:** search and serve memory through CLI, REST API, or MCP.
- **Traceable:** keep source material and linked knowledge together.

> ContextLedger is an implementation of the [AI Memory OS](docs/architecture.md) architecture. It is not an agent; it is the memory infrastructure agents use.

## See the memory workflow

![Animated ContextLedger workflow: Capture, Process, Link, Index, Serve](docs/contextledger-flow.svg)

The existing terminal demo shows the working CLI flow:

![ContextLedger terminal demo](docs/demo.gif)

*Initialize a vault, capture a source, process it into linked knowledge, index it in SQLite, search with BM25 scores, inspect graph health, and diagnose issues.*

## Get started

**Requirements:** Python 3.11+ and SQLite with FTS5 support.

```bash
git clone https://github.com/zseeker0/ContextLedger.git
cd ContextLedger
./install.sh
memory --help
```

Create your first vault and run the core loop:

```bash
memory init ~/my-vault
memory --vault ~/my-vault capture file ./my-notes.md
memory --vault ~/my-vault process
memory --vault ~/my-vault index --apply
memory --vault ~/my-vault search "your query"
```

See the [full Quickstart](docs/quickstart.md), including Termux on Android.

## How it works

```mermaid
flowchart LR
    A["Sources"] --> B["Capture"]
    B --> C["Raw Markdown"]
    C --> D["Process"]
    D --> E["Linked knowledge notes"]
    E --> F["SQLite + FTS5 index"]
    F --> G["Search"]
    G --> H["CLI"]
    G --> I["REST API"]
    G --> J["MCP agents"]
```

The source of truth is a human-editable Markdown vault. SQLite is the retrieval index—not a replacement for your files.

## What you get

| Capability | What it does |
|---|---|
| Markdown vault | Keeps project knowledge readable and editable |
| Capture providers | Ingests source material into the vault |
| Processing pipeline | Creates knowledge notes and topic hubs |
| Knowledge graph | Tracks wikilinks and relationships |
| BM25 search | Retrieves relevant notes using SQLite FTS5 |
| Graph health | Reports connectivity and isolated notes |
| REST API | Exposes memory over localhost HTTP |
| MCP server | Makes memory tools available to compatible AI agents |
| Context bridge | Copies retrieved context for mobile AI apps |
| Optional Qdrant | Adds semantic search when configured |

## Interfaces

| Interface | Best for | How it connects |
|---|---|---|
| CLI | People, scripts, automation | `memory` command |
| REST API | Apps and local gateways | HTTP, localhost by default |
| MCP server | AI assistants and agents | stdio JSON-RPC |
| Markdown vault | Obsidian and manual editing | Files on disk |
| Context bridge | Mobile AI apps | `cl-context` clipboard workflow |

Any agent that supports MCP or HTTP can integrate with ContextLedger. The context bridge also helps move retrieved project context into mobile chat apps.

## Current release

**v0.1.2 — first working release**

The repository currently documents **93 passing tests** covering the CLI, API, MCP, search, graph, processor, and integration paths. Check the workflow badges above for the latest CI state.

| Area | Status |
|---|---|
| Vault initialization and file capture | Working |
| Processing and knowledge graph | Working |
| SQLite FTS5 and BM25 search | Working |
| Graph health and diagnostics | Working |
| REST API and MCP server | Working |
| Optional semantic search via Qdrant | Available |

**Next:** v0.2 is planned to add Git-backed memory history and drift checks. See the [Roadmap](#roadmap).

## Roadmap

| Version | Focus | Status |
|---|---|---|
| v0.1.2 | Capture, process, index, search, and serve | Released |
| v0.2 | Git-backed memory history and drift checks | Planned |
| v0.3 | Retrieval explainability and provenance | Planned |

## Project layout

```text
vault/
├── raw/                  # Captured source material
├── wiki/
│   ├── generated/        # Generated knowledge notes
│   └── hubs/             # Topic maps (MOCs)
├── data/
│   └── memory.db         # SQLite retrieval index
└── _index.md             # Vault entry point
```

## Testing

```bash
pytest -q
```

For development setup and contribution guidelines, see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

ContextLedger is licensed under [GNU GPL-3.0](LICENSE).
