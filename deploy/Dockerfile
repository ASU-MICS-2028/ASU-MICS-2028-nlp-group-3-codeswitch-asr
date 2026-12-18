# CPU image for the web app + API. Models are mounted at /app/runs (our fine-tuned Whisper + Ga MT);
# NLLB and base Whisper download into /app/hf on first use (volume, so only once).
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
# torchcodec from the CPU index too: the PyPI build needs CUDA libraries (libnvrtc) and fails to load
RUN pip install --no-cache-dir torch torchaudio torchcodec --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir "transformers>=4.44" sentencepiece numpy fastapi "uvicorn[standard]" \
    python-multipart huggingface_hub anthropic
WORKDIR /app
COPY src/ src/
COPY app/server.py app/server.py
COPY results/lid.json results/lid.json
COPY --from=web /web/dist web/dist
ENV PYTHONPATH=/app/src HF_HOME=/app/hf GA_MT=runs/opus-mt-gaa-en PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["uvicorn", "app.server:api", "--host", "0.0.0.0", "--port", "8000"]
