# Virtual API Service Builder

A working title. The product lets a team design, test and release virtual API services inside a Claude conversation, as an MCP App.

## What is in this repository

| Path | What it is |
|---|---|
| `virtual-api-service-build-kit.zip` | The requirements, the record of the mockup, the brief for the build, the flows and the sample data. The requirements in it are the source of truth |
| `diagrams/` | The accepted diagrams. The code follows them |
| `service_builder/` | The product's server, in Python |
| `tests/` | The tests of the rules, and the sample services |
| `worker/` | How the worker's llama-cpp is started |
| `spike/` | Stage 0 of the build: a hello-world MCP App that confirms the route. Not part of the product |
| `scripts/rebuild_kit.py` | Rebuilds the kit ZIP after the requirements change |

The kit is unzipped to `virtual-api-service-build-kit/`, which git ignores. So are `.venv/` for Python, `.tools/` for Node.js, `data/` for the database and the log, and `worker/models/` for the model file.

## The parts of the server

Diagram CD-2 names twelve parts. Each one is a file of `service_builder`, and a part is added in the stage that first needs it.

| Part of CD-2 | File | Since |
|---|---|---|
| Tools | `tools.py` | Stage 1 |
| Operations | `operations.py` | Stage 1 |
| Call checks | `call_checks.py`, with `names.py` and `refusal.py` | Stage 1 |
| Store | `store.py`, with `schema.sql` | Stage 1 |

`server.py` puts the parts together, `settings.py` holds the settings, and `__main__.py` starts the process.

## Run it

Everything runs from the top of the repository.

```bash
.venv/bin/python -m pytest tests -q
```

```bash
tmux new-session -d -s vas-server ".venv/bin/python -m service_builder"
```

```bash
tmux kill-session -t vas-server
```

The server listens on port 8765, on this machine's own address only. Its database is `data/service-builder.db` and its log is `data/server.log`.

To put the six sample services into the database, in their starting state:

```bash
.venv/bin/python -m tests.load_sample_services
```

## Settings

| Environment variable | Default | What it sets |
|---|---|---|
| `VAS_PORT` | `8765` | The port of the server |
| `VAS_DATABASE` | `data/service-builder.db` | The database file |
| `VAS_LOG_FILE` | `data/server.log` | The log file |
