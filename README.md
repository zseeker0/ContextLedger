<div align="center">

![ContextLedger — Project Banner](docs/WhatsApp%20Image%202026-12-27%20at%208.25.16%20PM.jpeg)

# ContextLedger

### Git for AI memory.

**Local-first · Human-editable · Versionable · Agent-ready**

[![Tests](https://github.com/zseeker0/ContextLedger/actions/workflows/tests.yml/badge.svg)](https://github.com/zseeker0/ContextLedger/actions/workflows/tests.yml)
[![CodeQL](https://github.com/zseeker0/ContextLedger/actions/workflows/codeql.yml/badge.svg)](https://github.com/zseeker0/ContextLedger/actions/workflows/codeql.yml)
[![Lint](https://github.com/zseeker0/ContextLedger/actions/workflows/lint.yml/badge.svg)](https://github.com/zseeker0/ContextLedger/actions/workflows/lint.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue.svg)](LICENSE)

**Persistent project memory for AI agents — stored as Markdown, indexed locally, and accessible through CLI, REST, and MCP.**

[Quick Start](#quick-install) · [Demo](#30-second-demo) · [Architecture](#architecture) · [Roadmap](#roadmap)

</div>

---

## What is ContextLedger?

Think of ContextLedger as a **well-organized notebook for your projects** — one that you and your AI assistant can use.

When you work on something over days, weeks, or months, useful information gets scattered across notes, files, and conversations. ContextLedger gives that information one organized home, so you can find it again instead of explaining everything from the beginning.

With ContextLedger, you can:

- **Save** useful notes, files, and project information.
- **Organize** related information so it is easier to follow.
- **Find** what you need when you need it.
- **Pick up where you left off** with help from an AI assistant.

Your information stays in files on your own device. You can read it, edit it, and keep control of it. ContextLedger is designed to work with different AI assistants rather than locking your notes into one service.

**You do not need to understand the technology behind it to understand the idea: keep your project knowledge in one place, and make it easy to find again.**

> **What is available today:** ContextLedger saves information as editable Markdown files, indexes it locally, and makes it searchable from the CLI, REST API, and MCP. The current development branch also includes recorded memory history, rollback, and read-only vault drift checks. See the release note below to distinguish released features from unreleased development work.

<div align="center">

![ContextLedger Demo](docs/demo.gif)

<sub>See the basic workflow: create a notebook, add information, organize it, search it, and check that everything is in order.</sub>

</div>

---

## Quick Install

```bash
git clone https://github.com/zseeker0/ContextLedger.git
cd ContextLedger
./install.sh
```

**Windows 10/11 (PowerShell):**

```powershell
git clone https://github.com/zseeker0/ContextLedger.git
Set-Location ContextLedger
Set-ExecutionPolicy -Scope Process Bypass
.\install.ps1
memory --help
```

The PowerShell installer creates an isolated environment under `%LOCALAPPDATA%\ContextLedger\venv` and adds `%USERPROFILE%\.local\bin` to your user PATH. Restart an existing terminal if it does not pick up the PATH change.

On Linux and Termux, the installer creates an isolated virtual environment under `~/.local/share/contextledger/venv` and installs the `memory` and `cl-context` commands under `~/.local/bin`. If your shell cannot find `memory`, add `~/.local/bin` to your PATH as described in the [quickstart](docs/quickstart.md#-localbin-not-on-path).

**Termux (Android):** Install build prerequisites first, then see [docs/quickstart.md](docs/quickstart.md#termux-android) for full instructions:

```bash
pkg install git python rust clang make pkg-config openssl libffi
```

## 30-Second Demo

Run these commands from the directory where you cloned ContextLedger. This example creates its input file and uses the same vault for every command:

```bash
mkdir -p ~/my-vault
cat > my-notes.md <<'EOF'
# Project notes

We decided to use SQLite FTS5 for local full-text search.
The memory store should remain human-editable Markdown.
EOF

memory init ~/my-vault
memory --vault ~/my-vault capture file my-notes.md
memory --vault ~/my-vault process
memory --vault ~/my-vault index --apply
memory --vault ~/my-vault search "SQLite" --status verified-auto
memory --vault ~/my-vault health
memory --vault ~/my-vault doctor
```

## Why ContextLedger

AI sessions lose context after compaction. Project decisions scatter across chats, notes, and terminals. Agents retrieve context without explaining where it came from.

**The problem:**
- Sessions forget project state after compaction
- Docs drift from what's actually deployed
- Agents can't explain why they retrieved specific context
- Memory is locked in proprietary formats or cloud services

**ContextLedger solves this** with a simple loop: **capture → process → link → index → search → serve**. Memory lives as Markdown you can edit, indexed in SQLite for fast search, and served through CLI, REST, or MCP for any agent to use.

Not an agent — the memory layer agents use.

## Current Release

**v0.1.3** — latest published stable release. The `main` branch is unreleased development code (`0.2.0.dev0`); it includes the v0.2 history and drift-check work, which is not yet part of the published stable release.

| Capability | Status |
|------------|--------|
| Vault init | working |
| Source capture (file) | working |
| Processing pipeline | working |
| Knowledge graph (wikilinks, MOCs) | working |
| SQLite + FTS5 indexing | working |
| BM25 search with scores | working |
| Graph health metrics | working |
| REST API (FastAPI) | working |
| MCP server (stdio) | working |
| Memory history, diffs, and rollback | available on `main` (unreleased) |
| Read-only vault drift checks | available on `main` (unreleased) |
| Git commits for processed vault changes | available on `main` (unreleased) |
| Automated test suite | verified in CI |

**Next:** v0.2 completes and stabilizes Git-backed history, drift checks, and provenance. The current `main` branch already contains the first history and drift-check implementation, but it remains development code until a tagged release is published. Install the latest stable release from GitHub Releases for production use.

## Integration Surface

ContextLedger provides four ways to access memory:

| Interface | For | Protocol |
|-----------|-----|----------|
| **CLI** | Humans, scripts | `memory` command |
| **REST API** | Apps, gateways | HTTP, bound to localhost (`127.0.0.1:9314`) |
| **MCP server** | AI agents | stdio JSON-RPC |
| **Markdown vault** | Obsidian, manual editing | Files on disk |
| **Context bridge** | Mobile AI apps | Clipboard copy/paste via `cl-context` |

Any agent that speaks MCP or HTTP can use ContextLedger as its memory layer. Mobile AI apps can use the context bridge to paste retrieved memory into Gemini, ChatGPT, Claude, or any other chat app.

## Features

- **Human-editable memory** — Markdown files you can inspect, edit, and version
- **Knowledge graph** — wikilinks and hub MOCs with SQLite relationship tracking
- **BM25 full-text search** — SQLite FTS5 with relevance scoring
- **Provider system** — extensible capture (file provider, custom sources)
- **Graph health metrics** — connectivity, isolated notes, component analysis
- **REST API** — FastAPI server bound to localhost by default (`127.0.0.1:9314`)
- **MCP server** — stdio JSON-RPC for AI agent integration
- **Context bridge** — clipboard integration for mobile AI apps (`cl-context`)
- **Optional Qdrant** — semantic search via vector embeddings

## CLI Commands

| Command | Description |
|---------|-------------|
| `memory init [path]` | Create a new vault |
| `memory capture <scheme> <target>` | Capture a source via provider |
| `memory process` | Process raw sources into knowledge notes |
| `memory index --apply` | Index vault into SQLite |
| `memory search "query"` | Full-text search with BM25 scores |
| `memory history list` | List recorded memory versions |
| `memory history diff` | Compare recorded versions |
| `memory history rollback` | Restore a previous recorded version |
| `memory history check` | Detect files changed outside recorded history |
| `memory health` | Graph connectivity report |
| `memory doctor` | Diagnose vault issues |
| `memory serve` | Start REST API server |
| `memory mcp` | Start MCP stdio server |
| `cl-context "query"` | Search and copy context to clipboard for AI apps |

## Architecture

```
Knowledge Sources → Processing Pipeline → Human-Editable Memory → SQLite → Search/API/MCP → Agents
```

Vault structure:

```
vault/
├── raw/              # Captured sources
├── wiki/
│   ├── generated/    # Auto-generated knowledge notes
│   └── hubs/         # Topic hub MOCs
├── data/memory.db    # SQLite database
└── _index.md         # Vault root
```

## Roadmap

| Version | Focus | Status |
|---------|-------|--------|
| **v0.1.3** | Core loop: capture, process, index, search, serve | released |
| **v0.2** | Git-backed memory history and drift checks | planned |
| **v0.3** | Retrieval explainability and provenance | planned |

Every release includes tests, demo updates, and docs updates.

## Comparison

| Feature | ContextLedger | Obsidian | Vector DB | Agent Framework |
|---------|:---:|:---:|:---:|:---:|
| Human-editable memory | yes | yes | no | varies |
| Knowledge graph | yes | yes | no | varies |
| Agent-ready API/MCP | yes | no | partial | yes |
| Shared by multiple agents | agent-ready (MCP/API) | no | partial | partial |
| Optional semantic search | yes | no | yes | varies |
| Local-first | yes | yes | varies | varies |

## Testing

```bash
pytest -q
```

Automated tests cover CLI, API, MCP, search, graph, processor, and integration.

## Documentation

- [Quickstart](docs/quickstart.md) — step-by-step guide
- [Architecture](docs/architecture.md) — system design and data model
- [API Reference](docs/api.md) — REST endpoint documentation
- [Contributing](CONTRIBUTING.md) — development setup and guidelines

## Requirements

- Python 3.11+
- SQLite with FTS5 support (included in Python's sqlite3 module)

## License

GPL-3.0
