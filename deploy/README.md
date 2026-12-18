# Deploying the web app (kasa.mesorablocks.online)

CPU is enough: about 5–15 s per recording. The server needs about 8 GB RAM, 8 GB disk, Docker, and ports 80/443.

## 1. Copy the code and the models to the server

The models are not in git (about 2.2 GB). From a machine that has them (`runs/` and `results/lid.json`):

```bash
ssh <server> 'git clone https://github.com/ASU-MICS-2028/ASU-MICS-2028-nlp-group-3-codeswitch-asr.git kasa'
rsync -avP runs/lora runs/lora_gamore runs/opus-mt-gaa-en <server>:kasa/runs/
rsync -avP results/lid.json <server>:kasa/results/
```

`runs/lora_gamore` is optional: without it, "Auto" falls back to LoRA for both language pairs.
`runs/opus-mt-gaa-en` is the Ga translation model with its converted `model.safetensors`.

## 2. Start the app (behind Coolify's Traefik, which serves HTTPS)

```bash
ssh <server>
cd kasa
HASH=$(openssl passwd -apr1 '<password>')   # passed through the environment: do not double the $ signs
KASA_AUTH="kasa:$HASH" docker compose -f deploy/docker-compose.yml up -d --build
```

Traefik routes `kasa.mesorablocks.online` to the container, gets a Let's Encrypt certificate (HTTPS is needed for the
phone microphone), redirects http to https, and asks for the password. The container exposes no port of its own.
The first English–Twi recording downloads NLLB-200 (2.5 GB) into a volume, so it is slow once.
To enable the Claude extraction engine, add `ANTHROPIC_API_KEY=...` before `docker compose`.

DNS: an A record `kasa` -> the server's IP.

## Data on the server

- `data/usage/events.jsonl` (in a Docker volume): recordings' transcripts, corrections and feedback. It holds no audio.
- `data/usage/audio/`: audio from patients who consented ("Keep audio" toggle).
- Back these up, and delete them after the project, as the data statement says.
