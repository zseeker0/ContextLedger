# Quickstart

Get a local ContextLedger vault running, then capture, process, index, and search your first source.

## Requirements

- Python 3.11+
- Git
- SQLite with FTS5 support (included with standard Python builds)

## Install

```bash
git clone https://github.com/zseeker0/ContextLedger.git
cd ContextLedger
./install.sh
memory --help
```

## Your first memory

Initialize a vault:

```bash
memory init ~/my-vault
```

Capture a local Markdown or text file:

```bash
memory --vault ~/my-vault capture file ./my-notes.md
```

Process the captured source into linked knowledge notes:

```bash
memory --vault ~/my-vault process
```

Build or refresh the SQLite index:

```bash
memory --vault ~/my-vault index --apply
```

Search your knowledge:

```bash
memory --vault ~/my-vault search "RAG"
```

Check graph health and diagnose issues:

```bash
memory --vault ~/my-vault health
memory --vault ~/my-vault doctor
```

## Start the REST API

```bash
memory --vault ~/my-vault serve
```

The API binds to localhost by default. See the [API reference](api.md) before exposing it beyond your machine.

## Termux (Android)

Install build prerequisites first:

```bash
pkg update
pkg install git python rust clang make pkg-config openssl libffi
git clone https://github.com/zseeker0/ContextLedger.git
cd ContextLedger
./install.sh
export PATH="$HOME/.local/bin:$PATH"
memory --help
memory init ~/my-vault
```

The first install may take several minutes while Rust compiles `pydantic-core`.

### Context bridge for mobile AI apps

The context bridge can copy retrieved project context to your clipboard for pasting into Gemini, ChatGPT, Claude, or another chat app.

```bash
# Start the API server for your vault
mkdir -p ~/.memory
openssl rand -hex 32 > ~/.memory/token
MEMORY_VAULT=~/my-vault memory serve --host 127.0.0.1 --port 9314 &

# Search and copy context
cl-context "what did we decide about this project?"
```

For automatic clipboard integration, install Termux:API:

```bash
pkg install termux-api
```

### Termux notes

- Avoid `/tmp/my-vault`; use `~/my-vault` or another writable path.
- If compilation reports a missing Android API level, set it with `export ANDROID_API_LEVEL=$(getprop ro.build.version.sdk)`.
- If `memory` is not found, add `~/.local/bin` to your PATH:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

## Troubleshooting

### Missing `python3-venv` on Debian or Ubuntu

```bash
sudo apt update
sudo apt install -y python3-venv
./install.sh
```

### Python version too old

Install Python 3.11 or newer, then rerun `./install.sh`.

### Command not found after installation

Ensure `~/.local/bin` is on your PATH:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

## Upgrade

From the cloned repository:

```bash
cd ContextLedger
git pull
./install.sh
```
