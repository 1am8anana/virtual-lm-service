# The worker

The product's own llama-cpp, which serves the worker's model. It runs on the processor only, in a container, and listens on port 8081 on this machine's own address. Requirements 10.4 has the decisions.

The other llama-cpp on this machine belongs to other work. Nothing here touches it.

## The model file

`LFM3-1.7B-Q4_K_M.gguf` from `LiquidAI/LFM3-1.7B-GGUF` on Hugging Face, 1.1 GB. It is kept in `worker/models/`, which git ignores.

```bash
curl -L -o worker/models/LFM3-1.7B-Q4_K_M.gguf https://huggingface.co/LiquidAI/LFM3-1.7B-GGUF/resolve/main/LFM3-1.7B-Q4_K_M.gguf
```

```bash
echo "3793e1e6e2266919d6e015287221b41100175a98eddaba92e111aed3b05c93c4  worker/models/LFM3-1.7B-Q4_K_M.gguf" | sha256sum -c -
```

## Start, stop, look

```bash
docker compose -f worker/compose.yaml up -d
```

```bash
docker compose -f worker/compose.yaml down
```

```bash
curl -s http://127.0.0.1:8081/health
```

```bash
docker logs --tail 50 vas-worker
```

The container starts again by itself after a restart of the machine.

## Check it

`spike/check_worker.py` tries the three ways to pass a schema, the fourteen schema features of the kit, and the sample service on its challenges.

```bash
.venv/bin/python spike/check_worker.py
```
