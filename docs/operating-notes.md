# Operating notes

How to run the Virtual API Service Builder on the internal server. Every command runs on the server, from the top of the repository.

> **Written on 2026-12-04, during the build, and brought up to date on 2026-12-09. The section "Where the worker runs" was added on 2026-12-15, when the worker with its keeper went live.** It describes the server with 18 tools, three prompts and the HTTP test endpoint, the worker, and the two views. The commands here were run on the server on that day, except four: `docker compose down`, `git pull`, going back to a backup, and a restart of the machine.

## What runs

| What | How it runs | Where it listens |
|---|---|---|
| The product's server | The container `vas-server` | Port 8765, on this machine's own address only |
| The worker | llama-cpp in the container `vas-worker`, started by the worker's keeper: on the graphics card while no other application uses it, and on the processor otherwise ("Where the worker runs", below) | Port 8081, on this machine's own address only |
| The development page of the views | `python3 -m http.server` in the tmux session `vas-views` | Port 8770, on this machine's own address only |

Nothing of the product needs the development page. It is there to look at the two views in a browser, with a pretend server behind them. It was stopped on 2026-12-08 and started again on the same day, when the user asked to see the views. It shows the views as they were last built: after a change, run `npm run build` in `views/` and load the page again. `views/README.md` says how to reach it from another computer. To stop it: `tmux kill-session -t vas-views`.

The spike of stage 0, on port 8080, also ran during the build. It was stopped on 2026-12-08. `spike/README.md` says how to start it again.

`compose.yaml` at the top of the repository describes the two containers. The server calls the worker over the containers' own network, and the Claude API over the internet, for the trainer and the reviewers.

Another llama-cpp runs on this machine for other work, on port 8888. The product does not use it. Do not stop or change it.

## Where things are

| What | Where | Kept by git |
|---|---|---|
| The code of the server | `service_builder/` | Yes |
| How the two containers are made and started | `Dockerfile`, `docker-entrypoint.sh`, `compose.yaml`, `compose.gpu.yaml` | Yes |
| The worker's keeper | `worker/keeper.py` | Yes |
| The link that hands the graphics card to the worker | `compose.override.yaml`, a link to `compose.gpu.yaml` | No |
| What the graphics card compiled at its first use | The Docker volume `vas_card-cache` | No |
| The database | `data/service-builder.db`, one SQLite file | No |
| The log | `data/server.log`, and up to five old ones beside it, `data/server.log.1` to `data/server.log.5` | No |
| Backups of the database | `data/backups/` | No |
| The Claude API key | `.env`, readable by this account only | No |
| Python and its packages, for the tests and the scripts | `.venv/` | No |
| Node.js, for the tests of the views | `.tools/node/` | No |
| The reference host of the MCP Apps SDK, for the end-to-end test | `.tools/ext-apps/`, `.tools/basic-host/` | No |
| The worker's model file | `worker/models/` | No |

The server's container keeps nothing of its own. The database and the log are in `data/`, which the container is handed. The server runs there as the account that owns `data/`, so what it writes belongs to that account.

## Start, stop, look

Start both containers. The first time, and after a change to the code, add `--build`:

```bash
docker compose up -d --build
```

Check that both say "healthy". The server needs about 20 seconds for that:

```bash
docker ps --filter name=vas-
```

Check that the server answers. A refusal that begins with `{"refused":true,"check":"no_such_service"` means it does:

```bash
curl -s -X POST http://127.0.0.1:8765/services/none -d '{}'
```

Check the worker:

```bash
curl -s http://127.0.0.1:8081/health
```

Restart the server only:

```bash
docker compose restart server
```

Stop both:

```bash
docker compose down
```

**What a restart of the server does.** A validation that was running is marked as stopped, and a steering run that was going is marked as failed. The draft then gets back the instruction it had before the run. So restart when nobody is in the middle of a run.

**After the machine restarts,** both containers are set to come back by themselves. That was not tried.

## Two commands to stay away from

`docker compose config` and `docker inspect vas-server` both print the Claude API key, because the container is handed the key as a setting. Do not run them where someone else can read the screen or the output.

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

```bash
docker compose up -d --build server
```

The tests run outside the containers, and need neither the worker nor the Claude API: they use stand-ins for both.

The last command also builds the views, inside the image, so a change to a view needs nothing more. The views have tests of their own: `views/README.md`.

A change to `service_builder/schema.sql` does not change a table that already exists in the database. During the build, such a table was dropped while it was empty and made again at the next start. That was done twice, last on 2026-12-04 for the table of steering runs. Once the database holds real data, a change to a table needs a step of its own.

## Stop a steering run

Ask Claude in the Claude desktop app to stop the run. Claude calls the tool `stop-steering`, and the run ends at once as "Stopped".

- The draft keeps the instruction of the best finished round, if one passed more challenges than the instruction the draft had before the run. Otherwise the draft gets that earlier instruction back.
- The call that is going is cut, and a round that is not finished does not count.
- Every finished round stays in the steering report, with its instruction, until a newer run starts on that service.
- A stopped run cannot be taken up again. A new run starts from round 1, and tests the baseline again.
- A call of the trainer that is cut this way is not in the log, and the Claude API may still bill what it had read and written by then.

A restart of the server's container also ends a run, but as "Failed", and it does not keep the best round. Use it only when the server no longer answers:

```bash
docker compose restart server
```

A restart also stops a validation that a teammate has running at that moment.

## Test the views end to end

`views/README.md` says how. In short: start the rig, run the test, stop the rig. One run starts a real prompt-steering run, which cost about 17 cents on the Claude API with `claude-opus-5-5` and about 30 cents with `claude-fable-5-2`, and makes services whose names start with `e2e-`, which it deletes at the end. Do not run it while a teammate has a run going: one steering run goes at a time on the whole server.

```bash
views/dev/e2e/rig.sh start
```

```bash
cd views && npm run e2e
```

```bash
views/dev/e2e/rig.sh stop
```

## Build the installer for teammates

`installer/virtual-api-service.mcpb` is a file that a teammate opens with the Claude desktop app, in place of editing the app's configuration by hand (`docs/setup-guide.md`, step 3). It holds the bridge, `mcp-remote` 0.17.4, and asks the teammate for a name and for the forwarded port. It holds no address of the internal server and no name of an account.

The built file is in the repository, so there is nothing to build until `installer/manifest.json` or the version of the bridge changes. Then raise `version` in the manifest, build, check, and commit the new file.

```bash
cd installer && npm install
```

```bash
cd installer && npm run build
```

```bash
cd installer && npm run check
```

The check unpacks the file, starts its bridge with the command the app would use, and saves a service through it. It runs on the internal server, with the product's server running, because it reads the database to see whose name was recorded. It makes the service `installer-check@checks.1.0` and deletes it again.

Nobody has installed the file in the Claude desktop app yet.

## The settings

The server reads its settings from environment variables. `README.md` at the top of the repository lists every setting and its default. To change one, add it under `environment` of the server in `compose.yaml`, and run `docker compose up -d`.

Two of them are set there now, as the user decided on 2026-12-15: `VAS_TRAINER_MODEL` is `claude-fable-5-2`, and `VAS_REVIEWER_MODEL` is `claude-opus-5-5`. Without the two lines, both are `claude-opus-5-5`. The server does not check a model's name at its start: a wrong name shows at the next call of the trainer or of a reviewer, which then fails. A token of `claude-fable-5-2` costs twice what a token of `claude-opus-5-5` costs.

The Claude API has two pairs of limits. A reviewer's call, and the trainer's call for a review standard, may take 110 seconds and 16,000 tokens: two tries must fit into the 240 seconds that Claude allows one tool call, so do not raise `VAS_CLAUDE_TIME_LIMIT_SECONDS` above 110. Inside a steering run, the trainer's calls for an instruction and for a diagnosis may take 600 seconds and 64,000 tokens, because no tool call waits for them. The tokens of an answer include what the model thinks first. When a run fails with "did not answer within the time limit" or "was cut off" in a round, these are the two to raise: `VAS_TRAINER_TIME_LIMIT_IN_A_RUN_SECONDS` and `VAS_TRAINER_MOST_TOKENS_IN_A_RUN`.

The Claude API key is the line `ANTHROPIC_API_KEY=` in `.env`. Git ignores that file, and `compose.yaml` hands what is in it to the server's container. Do not copy the key anywhere else, and do not print the file.

## The logs

`data/server.log` has one line for each call of a tool, and one for each call to the Claude API. Two calls are left out, because an open view makes them every 5 seconds: a schema UI that asks for the state of its proposal, and a steering progress view that asks how its run is going.

When the log reaches 5 megabytes, the server sets it aside as `data/server.log.1` and begins a new one. It keeps five old files, and `data/server.log.5` is the oldest. So the log takes 30 megabytes at most, and the oldest lines are lost when a file is dropped. Two settings change the numbers: `README.md` lists them.

```bash
tail -n 50 data/server.log
```

What the containers themselves print:

```bash
docker logs --tail 50 vas-server
```

```bash
docker logs --tail 50 vas-worker
```

Docker keeps what each container prints in files of 5 megabytes, six for each container, and drops the oldest. `compose.yaml` sets that. Until 2026-12-08 it kept everything.

## Where the worker runs

> **Live since 2026-12-15.** On this machine the link below is made, and the slow first call was made that day.

The worker runs on the graphics card while no other application uses the card, and on the processor otherwise. The worker's keeper, `worker/keeper.py`, chooses. It runs in the container `vas-worker`, starts llama-cpp there, and looks at the card every 15 seconds. Requirements 10.4 and diagram FC-4 have the rules. In short:

- The card counts as free while other applications hold less than 100 MB of its memory.
- The worker moves only when it has had no call for ten minutes. A move takes about 6 seconds, and a call in those seconds would stop a validation or fail a steering run. After a start of the container, the ten minutes count from that start.
- On the card the worker holds about 1.7 GB of the card's 11 GB. On the processor it holds nothing there.

Where the worker is now, and why. The keeper prints a line at every start and at every move, and Docker puts the time in front, in UTC:

```bash
docker logs --timestamps vas-worker 2>&1 | grep "keeper:" | tail -n 5
```

What the card holds:

```bash
nvidia-smi --query-gpu=memory.used,memory.total --format=csv
```

**Hand the card to the worker, once on a machine with a card.** `compose.gpu.yaml` asks Docker for the card. Docker Compose reads it by itself when it is linked under the name `compose.override.yaml`, which git ignores:

```bash
ln -s compose.gpu.yaml compose.override.yaml
```

Without that link the worker runs on the processor, and the keeper says "no graphics card is in reach". On a machine with no card, leave the link out: Docker Compose does not start a container that asks for a card there. To take the worker off the card for good, remove the link and run `docker compose up -d worker`.

**The first start on the card is slow, once.** The card compiles its programs at first use: the first start took about 80 seconds, and the first call after it 108 seconds, which is longer than the limit of 60 seconds for one answer. So after the first start, make one call by hand and wait for it. What the card compiled is kept in the Docker volume `vas_card-cache`, so every later start takes about 6 seconds.

**The keeper's settings.** Set them under `environment` of the worker in `compose.yaml`, and run `docker compose up -d worker`.

| Environment variable | Default | What it sets |
|---|---|---|
| `VAS_CARD_FREE_BELOW_MEGABYTES` | `100` | The card counts as free while other applications hold less than this |
| `VAS_CARD_LOOK_EVERY_SECONDS` | `15` | How often the keeper looks at the card |
| `VAS_WORKER_QUIET_SECONDS` | `600` | How long the worker must have had no call before it moves |

**After a change to the worker.** Do it when no validation and no steering run is going, because the worker is away for some seconds. After a change to the worker's part of `compose.yaml`:

```bash
docker compose up -d worker
```

After a change to `worker/keeper.py` alone:

```bash
docker compose restart worker
```

## When the worker is slow

While the worker is on the processor, it shares it with other people's work. When another job takes every thread, one answer can take minutes in place of seconds. Every call then fails with "no usable answer", because the limit for one answer is 60 seconds, and a validation fails every challenge. Nothing is wrong with the product then. Look at the load:

```bash
cut -d' ' -f1-3 /proc/loadavg
```

A load far above 16, the number of threads of this machine, means the processor is taken. On 2026-12-04, with a load of 26, one small answer took 105 seconds in place of 2.

## Back up the database

This copies the database safely while the server runs, into `data/backups/`, under a name with the date and the time.

```bash
.venv/bin/python -m scripts.backup_database
```

To go back to a backup: stop the server, copy the backup over `data/service-builder.db`, and start the server.

Since requirements v0.91 a run can end as "Stopped". A database from before that allows only the five older endings, so the server changes the table `steering_run` once, at its first start with that version, and keeps every row. On the internal server this was done on 2026-12-15, with the backup `data/backups/service-builder-20261215-190222.db` made just before it.

## What the Claude API has cost

This adds up the tokens of every call in the log and in the old log files that are still kept, by role and by model, and gives the cost at the prices written in the script. Check those prices against Anthropic's price list when it matters: they were right on 2026-12-04, and the lines for `claude-fable-5-2` and for the cache on 2026-12-15. A model the script has no price for is listed without a cost, and is left out of the sum.

```bash
.venv/bin/python -m scripts.claude_api_cost
```

The exact figure is in the Claude Console, under usage. A call that ran into its time limit is not in the log, so the script does not count it, and the Claude API may still bill what it had read and written by then.

A run on a real service costs far more than the small runs of the tests. Measured on 2026-12-15 with `claude-fable-5-2`, on a service with 90 challenges, review mode and a review standard of 29,000 characters: the baseline alone cost about 2.32 US dollars, because each of its 8 reviewer calls carries the whole review standard. That was before the prompt cache, and with `claude-fable-5-2` for the reviewers too. Estimated, not measured, for the same service as the server is set now: the baseline about 60 cents, round 1 about 3.70 US dollars and each later round about 2.40. So a run of 3 rounds costs about 9 US dollars, and a run to a round limit of 15 about 38. Measured on that service on 2026-12-15: the baseline and six rounds cost about 16.76 US dollars, about 2.75 a round, and a round took about 7 minutes. Before a long run, look at the round limit.

The server uses the prompt cache of the Claude API. The part of a call that later calls send again is kept there for one hour, and a later call reads it at a small part of the price. A line of the log counts three kinds of tokens in: the tokens at the full price, the tokens written to the cache, which cost twice as much, and the tokens read from the cache. In a validation the first reviewer call writes and the others read. In a steering run the trainer's calls of round 1 write, and the calls of the later rounds read. When the lines of a long run show nothing read from the cache, something changes the start of the calls, and the run pays twice the price for nothing: look at it before the next run.

## The sample services

This puts the six fictional services of the flows into the database, in their starting state. It deletes those six first, with their challenges and reports, and leaves every other service alone. It is for trying things during the build, not for a database that people rely on. Do not run it while a validation or a steering run is going on one of the six: the run then breaks, because what it works on is gone. That happened once on 2026-12-04.

```bash
.venv/bin/python -m tests.load_sample_services
```

## Known limits in UAT

- There is no login besides SSH, and no permissions: everyone can change every draft.
- The server is one process. If it stops, runs that were going are lost, as above.
- One steering run goes at a time on the whole server, and the worker answers one request at a time.
- On the processor, the worker shares it with other work on the machine, as above. On the graphics card, it holds 1.7 GB, and leaves only after ten minutes without a call.
- Nobody is told when a long validation finishes. The user asks.
