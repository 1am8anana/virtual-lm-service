# Virtual API Service Builder

A working title. The product lets a team design, test and release virtual API services inside a Claude conversation, as an MCP App.

## What is in this repository

| Path | What it is |
|---|---|
| `virtual-api-service-build-kit.zip` | The requirements, the record of the mockup, the brief for the build, the flows and the sample data. The requirements in it are the source of truth |
| `diagrams/` | The accepted diagrams. The code follows them |
| `service_builder/` | The product's server, in Python |
| `tests/` | The tests of the rules, with stand-ins for the worker and for the Claude API, and the sample services |
| `views/` | The two views of the MCP App, in TypeScript: the schema UI and the steering progress view, with a development page that stands in for Claude. `views/README.md` has the commands |
| `compose.yaml`, `compose.gpu.yaml`, `Dockerfile` | How the product's server and the worker are kept running, in two containers. The second file hands the graphics card to the worker, on a machine that has one |
| `worker/` | The worker's keeper, which starts llama-cpp on the graphics card or on the processor, the worker's model file, and notes on the worker |
| `spike/` | Stage 0 of the build: a hello-world MCP App that confirms the route. Not part of the product |
| `docs/` | The setup guide for teammates and the operating notes |
| `installer/` | The installer for teammates, `virtual-api-service.mcpb`: a file the Claude desktop app opens, which holds the bridge to the server. With what it is built from. `docs/operating-notes.md` has the commands |
| `scripts/` | Small helpers: rebuild the kit ZIP after the requirements change, back up the database, and add up what the Claude API has cost |

The kit is unzipped to `virtual-api-service-build-kit/`, which git ignores. So are `.venv/` for Python, `.tools/` for Node.js, `data/` for the database and the log, and `worker/models/` for the model file.

## The parts of the server

Diagram CD-2 names twelve parts. Each one is a file of `service_builder`, and a part is added in the stage that first needs it.

| Part of CD-2 | File | Since |
|---|---|---|
| Tools | `tools.py` | Stage 1 |
| HTTP endpoint | `http_endpoint.py` | Stage 3 |
| Operations | `operations.py` | Stage 1 |
| Call checks | `call_checks.py`, with `names.py` and `refusal.py` | Stage 1 |
| Steering engine | `steering_engine.py`, with `steering_report.py` | Stage 7 |
| Validation | `validation.py` | Stage 5 |
| Trainer | `trainer.py` | Stage 6 |
| Reviewers | `reviewers.py`, with `reviewer_response.schema.json` | Stage 6 |
| Run a service | `run_a_service.py`, with `failure.py` | Stage 3 |
| Store | `store.py`, with `schema.sql` | Stage 1 |
| Claude API client | `claude_api_client.py` | Stage 6 |
| Worker client | `worker_client.py` | Stage 3 |

`schemas.py` checks a value against a JSON Schema and says in plain words what does not fit.

`server.py` puts the parts together, `settings.py` holds the settings, and `__main__.py` starts the process.

`prompts.py` holds the three ready-made messages for a teammate who is new: `get-started`, `new-service` and `continue-service`. They are fixed text and reach no operation, so CD-2 does not draw them.

## Run it

Everything runs from the top of the repository.

```bash
.venv/bin/python -m pytest tests -q
```

```bash
docker compose up -d --build
```

```bash
docker compose down
```

The second command builds the server's image, with the views inside it, and starts the server and the worker. `docs/operating-notes.md` has the rest.

The server has 19 tools: 16 for Claude, and 3 that only a view calls. `write-spec` opens the schema UI in the conversation, and `steering` opens the steering progress view. `write-spec` also takes the order of the fields as two lists of names, because a schema can lose that order on its way to the server. The server also offers three prompts, which are ready-made messages for a teammate who is new.

The server listens on port 8765, on this machine's own address only. Its database is `data/service-builder.db` and its log is `data/server.log`. When the log reaches 5 megabytes, the server sets it aside as `data/server.log.1` and begins a new one. It keeps five old files.

The log has one line for every call to the Claude API, with the tokens in and out. To see them:

```bash
grep -h claude_api_client data/server.log*
```

To put the six sample services into the database, in their starting state:

```bash
.venv/bin/python -m tests.load_sample_services
```

## Settings

| Environment variable | Default | What it sets |
|---|---|---|
| `VAS_HOST` | `127.0.0.1` | The address the server listens on. In its container it is `0.0.0.0`, and the container's port is published on this machine's own address only |
| `VAS_PORT` | `8765` | The port of the server |
| `VAS_DATABASE` | `data/service-builder.db` | The database file |
| `VAS_LOG_FILE` | `data/server.log` | The log file |
| `VAS_LOG_MEGABYTES` | `5` | How large the log file grows before it is set aside and a new one is begun |
| `VAS_OLD_LOGS_KEPT` | `5` | How many old log files are kept. With `0` here or in the line above, the log is never set aside and grows without limit |
| `VAS_VIEWS_FOLDER` | `views/dist` | Where the built views are. The server's image has them. Outside it, build them first: `views/README.md` |
| `VAS_WORKER_URL` | `http://127.0.0.1:8081` | The address of the worker's llama-cpp |
| `VAS_WORKER_SLOTS` | `1` | How many requests the worker takes at once |
| `VAS_WORKER_TIME_LIMIT_SECONDS` | `60` | The time limit for one answer of the worker |
| `VAS_MOST_CHALLENGES` | `100` | The most challenges a service holds |
| `VAS_VALIDATE_WAIT_SECONDS` | `180` | How long `validate` waits before it answers "still running" |
| `VAS_VIEW_ASKS_EVERY_SECONDS` | `5` | How often an open view asks the server for the state of its proposal or of its run |
| `VAS_TRAINER_MODEL` | `claude-opus-5-5` | The Claude model of the trainer |
| `VAS_REVIEWER_MODEL` | `claude-opus-5-5` | The Claude model of the reviewers |
| `VAS_CLAUDE_TIME_LIMIT_SECONDS` | `110` | The time limit for one call of a reviewer, and for the trainer's call for a review standard. Two tries must fit into the 240 seconds of one tool call |
| `VAS_CLAUDE_MOST_TOKENS` | `16000` | The most tokens one such answer may have, with the model's thinking |
| `VAS_TRAINER_TIME_LIMIT_IN_A_RUN_SECONDS` | `600` | The time limit for one call of the trainer inside a steering run: an instruction, or a diagnosis |
| `VAS_TRAINER_MOST_TOKENS_IN_A_RUN` | `64000` | The most tokens one such answer may have, with the model's thinking |
| `VAS_MOST_RESULTS_FOR_ONE_REVIEWER` | `10` | The most results one reviewer is given |
| `VAS_LONGEST_EXPLANATION` | `300` | The most characters kept of a reviewer's explanation |
| `VAS_DEFAULT_ROUND_LIMIT` | `3` | The round limit of a steering run that is given none |
| `ANTHROPIC_API_KEY` | none | The Claude API key, for the trainer and the reviewers |

The key goes into the file `.env` at the top of the repository, as in `.env.example`. Git ignores that file. `compose.yaml` hands what is in it to the server's container, and sets the two settings that differ inside a container: `VAS_HOST` and `VAS_WORKER_URL`. Since 2026-12-15 it also sets the two models, as the user decided: `claude-fable-5-2` for the trainer and `claude-opus-5-5` for the reviewers. A server started by hand, outside a container, reads `.env` itself.
