# ContextLedger Architecture

ContextLedger is a local-first, human-editable memory system for AI agents. Knowledge lives on disk as Markdown in an Obsidian-compatible vault; SQLite provides a fast retrieval index.

## System overview

```mermaid
flowchart TB
    subgraph Inputs["Knowledge sources"]
      S1["Local files"]
      S2["Future providers"]
    end
    subgraph Pipeline["ContextLedger pipeline"]
      C["Capture provider"] --> R["raw/*.md"]
      R --> P["Processor"]
      P --> W["wiki/generated/*.md"]
      P --> H["wiki/hubs/*.md"]
      W --> X["Indexer"]
      H --> X
      X --> DB[("SQLite · FTS5")]
    end
    subgraph Access["Ways to use memory"]
      CLI["CLI"]
      API["REST API"]
      MCP["MCP server"]
      BRIDGE["Context bridge"]
    end
    S1 --> C
    S2 --> C
    DB --> CLI
    DB --> API
    DB --> MCP
    DB --> BRIDGE
    style DB fill:#102d46,stroke:#22d3ee,color:#e5f4ff
    style C fill:#102d46,stroke:#22d3ee,color:#e5f4ff
    style P fill:#102d46,stroke:#22d3ee,color:#e5f4ff
```

**Design principle:** Markdown is the human-owned source of truth. SQLite is a rebuildable index that supports search and graph queries.

## Core lifecycle

1. **Capture** — a provider ingests a source and writes it to `raw/<slug>.md`, including origin and capture-time metadata.
2. **Process** — the processor reads raw sources, extracts keywords, classifies topic hubs, finds related notes, and writes knowledge notes under `wiki/generated/` and topic maps under `wiki/hubs/`.
3. **Link** — generated notes connect through wikilinks and hub pages.
4. **Index** — the indexer scans the vault, parses frontmatter and links, upserts records into SQLite, and rebuilds relationship edges.
5. **Search and serve** — BM25 full-text search powers the CLI, REST API, MCP tools, and context bridge.

## Provider pipeline

```text
CLI / API / MCP
      |
      v
CaptureProvider.capture(target)
      |
      v
RawSource (title, content, metadata)
      |
      +----> raw/ source file
      |
      v
processor.py
      |
      +----> wiki/generated/ knowledge notes
      |
      +----> wiki/hubs/ topic maps
      |
      v
SQLite index and relationship graph
```

- `CaptureProvider` is an abstract base class with a `capture(target)` method returning a `RawSource`.
- The built-in `file` provider reads local files.
- Additional providers can implement the same interface and register through `providers/__init__.py`.
- Raw sources are Markdown files with YAML frontmatter for origin and capture timestamp.

## Data model

### Vault layout

| Path | Purpose |
|---|---|
| `_index.md` | Vault root index |
| `00-Inbox/` | Quick captures and bookmarks |
| `04-Knowledge/` | Reference knowledge |
| `raw/` | Source material before processing |
| `wiki/generated/` | Generated knowledge notes |
| `wiki/hubs/` | Topic hub maps |
| `data/memory.db` | SQLite retrieval index |

### SQLite

The database stores memory records and relationships. Full-text search uses an FTS5 virtual table (`memories_fts`) kept synchronized with triggers.

```sql
memories (
    id TEXT PRIMARY KEY,
    type TEXT,
    title TEXT,
    content TEXT,
    source TEXT,
    importance INTEGER,
    tags TEXT,
    created_at TEXT,
    updated_at TEXT,
    accessed_at TEXT,
    access_count INTEGER,
    archived INTEGER,
    vault_path TEXT,
    embedding_id TEXT
);

memory_relationships (
    id TEXT PRIMARY KEY,
    source_id TEXT REFERENCES memories(id),
    target_id TEXT REFERENCES memories(id),
    relationship_type TEXT,
    created_at TEXT
);
```

## Interfaces

| Interface | Purpose | Transport |
|---|---|---|
| CLI | Humans, scripts, automation | `memory` command |
| REST API | Apps and local gateways | HTTP, localhost by default |
| MCP server | AI agent integration | stdio JSON-RPC |
| Context bridge | Mobile AI apps | Clipboard workflow |

The FastAPI server defaults to `127.0.0.1:9314`. See [API Reference](api.md). The MCP server exposes tools for search, capture, process, index, stats, health, and doctor operations.

## CLI design

The entry point is `memory.cli:main`, registered through `pyproject.toml` under `[project.scripts]`. Commands are dispatched through argparse subparsers.

| Command | Purpose |
|---|---|
| `init` | Create a vault |
| `capture` | Capture a source through a provider |
| `process` | Turn raw sources into knowledge notes |
| `index` | Index the vault into SQLite |
| `search` | Full-text search |
| `health` | Report graph connectivity |
| `doctor` | Diagnose vault issues |
| `serve` | Start the REST API |
| `mcp` | Start the MCP stdio server |

## Optional semantic search

When the Qdrant extra is installed, semantic search is available through `memory/semantic.py`. Embeddings are generated through a local Ollama instance (currently documented with `nomic-embed-text`) and stored in a Qdrant collection. The doctor command checks Qdrant connectivity.

## Graph analysis

The graph module resolves `[[wikilinks]]` and Markdown links, then computes connectivity, isolated notes, and component sizes. These metrics power `memory health`.

## Security and locality

- The API binds to localhost by default; expose it to a network only with an explicit security configuration.
- Keep vault files under your control and back them up like other project data.
- Treat imported source content as untrusted input when connecting external providers or agents.
