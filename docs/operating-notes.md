# Operating notes

How to run the Virtual API Service Builder on the internal server. Every command runs on the server, from the top of the repository.

> **Draft, written on 2026-12-04, during the build.** It describes what is built so far: the server with 14 tools and the HTTP test endpoint, and the worker. The two views are not built yet. The commands here were run on the server on that day, except four: `tmux attach`, stopping the worker with `down`, `git pull`, and going back to a backup.

## What runs

| What | How it runs | Where it listens |
|---|---|---|
| The product's server | A Python process, in the tmux session `vas-server` | Port 8765, on this machine's own address only |
| The worker | llama-cpp in the container `vas-worker`, on the processor only | Port 8081, on this machine's own address only |
| The spike of stage 0 | A Python process, in the tmux session `vas-spike` | Port 8080. Stop it when the spike is finished |

The Claude API is called over the internet, for the trainer and the reviewers.

Another llama-cpp runs on this machine for other work, on port 8888. The product does not use it. Do not stop or change it.

## Where things are

| What | Where | Kept by git |
|---|---|---|
| The code of the server | `service_builder/` | Yes |
| The database | `data/service-builder.db`, one SQLite file | No |
| The log | `data/server.log` | No |
| Backups of the database | `data/backups/` | No |
| The Claude API key | `.env`, readable by this account only | No |
| Python and its packages | `.venv/` | No |
| Node.js, for building the views later | `.tools/node/` | No |
| The worker's model file | `worker/models/` | No |
| How the worker is started | `worker/compose.yaml` | Yes |

## The product's server

Start it:

```bash
tmux new-session -d -s vas-server ".venv/bin/python -m service_builder"
```

It needs about 7 seconds before it answers. Check that it does:

```bash
curl -s -X POST http://127.0.0.1:8765/services/none -d '{}'
```

A refusal that begins with `{"refused":true,"check":"no_such_service"` means it is running.

Stop it:

```bash
tmux kill-session -t vas-server
```

Look at it while it runs. Press Ctrl+B, then D, to leave it running:

```bash
tmux attach -t vas-server
```

**What a restart does.** A validation that was running is marked as stopped, and a steering run that was going is marked as failed. The draft then gets back the instruction it had before the run. So restart when nobody is in the middle of a run.

**After the machine restarts,** the worker comes back by itself, and the product's server does not. Start it by hand. How the server is kept running for good is still to be chosen.

## The worker

Start it, stop it, and check it:

```bash
docker compose -f worker/compose.yaml up -d
```

```bash
docker compose -f worker/compose.yaml down
```

```bash
curl -s http://127.0.0.1:8081/health
```

Its log:

```bash
docker logs --tail 50 vas-worker
```

`worker/README.md` has where the model file comes from and its checksum.

## Update the server

```bash
git pull
```

```bash
.venv/bin/python -m pip install -r requirements.txt
```

```bash
.venv/bin/python -m pytest tests -q
```

Then stop the server and start it again. The tests need neither the worker nor the Claude API: they use stand-ins for both.

A change to `service_builder/schema.sql` does not change a table that already exists in the database. During the build, such a table was dropped while it was empty and made again at the next start. Once the database holds real data, a change to a table needs a step of its own.

## The settings

The server reads its settings from environment variables, and from the file `.env` when it starts. `README.md` at the top of the repository lists every setting and its default. A new value needs a restart.

The Claude API key is the line `ANTHROPIC_API_KEY=` in `.env`. Git ignores that file. Do not copy the key anywhere else, and do not print the file.

## The log

`data/server.log` has one line for each call of a tool, and one for each call to the Claude API. It grows without limit, so look at its size from time to time.

```bash
tail -n 50 data/server.log
```

## Back up the database

This copies the database safely while the server runs, into `data/backups/`, under a name with the date and the time.

```bash
.venv/bin/python -m scripts.backup_database
```

To go back to a backup: stop the server, copy the backup over `data/service-builder.db`, and start the server.

## What the Claude API has cost

This adds up the tokens of every call in the log, by role and by model, and gives the cost at the prices written in the script. Check those prices against Anthropic's price list when it matters: they were right on 2026-12-04.

```bash
.venv/bin/python -m scripts.claude_api_cost
```

The exact figure is in the Claude Console, under usage.

## The sample services

This puts the six fictional services of the flows into the database, in their starting state. It deletes those six first, with their challenges and reports, and leaves every other service alone. It is for trying things during the build, not for a database that people rely on.

```bash
.venv/bin/python -m tests.load_sample_services
```

## Known limits in UAT

- There is no login besides SSH, and no permissions: everyone can change every draft.
- The server is one process. If it stops, runs that were going are lost, as above.
- One steering run goes at a time on the whole server, and the worker answers one request at a time.
- Nobody is told when a long validation finishes. The user asks.
