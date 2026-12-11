# Backend image: the api and maintenance; the worker adds the inference dependencies (ADR-0001).
#   dev / prod                 api and maintenance
#   worker-dev / worker        the same code plus requirements-inference.txt (PyTorch for CPU)
FROM python:3.11-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
# FFmpeg: ffprobe validates the received audio by its content (add-class-reception).
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
# requirements*.txt say what is needed; constraints.txt, the version of everything that brings
# (run make python-lock also if pip finds conflicting versions here). The check stops the build
# if something was installed at another version.
COPY scripts/check-constraints.py /usr/local/lib/coteach/
COPY requirements.txt constraints.txt ./
RUN pip install -r requirements.txt -c constraints.txt \
    && python /usr/local/lib/coteach/check-constraints.py constraints.txt

# Development: make, test and lint tools; the source is mounted by compose.override.yaml.
FROM base AS dev
ENV RUFF_NO_CACHE=true
RUN apt-get update \
    && apt-get install -y --no-install-recommends make \
    && rm -rf /var/lib/apt/lists/*
COPY requirements-dev.txt .
RUN pip install -r requirements-dev.txt -c constraints.txt \
    && python /usr/local/lib/coteach/check-constraints.py constraints.txt
COPY . .
EXPOSE 8000
CMD ["make", "dev"]

# Production: only the application code, run by an unprivileged user.
FROM base AS prod
COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app
# Private audio directory (AUDIO_STORAGE_DIR), writable only by the app user.
RUN useradd --create-home --uid 10001 app \
    && mkdir -p data/audio \
    && chown -R app:app data \
    && chmod -R 700 data
USER app
EXPOSE 8000
CMD ["sh", "-c", "python -m app.db.migrate && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]

# Exact Linux CPU llama.cpp used by Qwen analysis. The worker runs without network after build;
# a later, explicitly validated deployment may provide a separate GPU image.
FROM debian:bookworm-slim AS llama-builder
ARG LLAMA_CPP_REVISION=72874f559c598b8f89fbb24864868337cf5afb4c
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates cmake curl g++ make
RUN mkdir -p /src/llama.cpp \
    && curl --fail --silent --show-error --location \
        "https://codeload.github.com/ggml-org/llama.cpp/tar.gz/${LLAMA_CPP_REVISION}" \
        | tar -xz --strip-components=1 -C /src/llama.cpp \
    && printf '%s\n' "$LLAMA_CPP_REVISION" > /src/llama.cpp/REVISION \
    && cd /src/llama.cpp \
    && cmake -S . -B build -DGGML_NATIVE=OFF -DLLAMA_BUILD_UI=OFF \
        -DLLAMA_USE_PREBUILT_UI=OFF \
    && cmake --build build --target llama-server --parallel 2

# Inference dependencies of the worker, kept out of the api and maintenance images (ADR-0003).
# PyTorch comes from its CPU index: the worker runs on CPU and the CUDA wheels are much larger.
FROM base AS inference
COPY requirements-inference.txt .
RUN pip install --extra-index-url https://download.pytorch.org/whl/cpu \
        -r requirements-inference.txt -c constraints.txt \
    && python /usr/local/lib/coteach/check-constraints.py constraints.txt
COPY --from=llama-builder /src/llama.cpp/build/bin/llama-server /usr/local/bin/llama-server
COPY --from=llama-builder /src/llama.cpp/build/bin/*.so /usr/local/lib/
COPY --from=llama-builder /src/llama.cpp/REVISION /usr/local/share/coteach/llama.cpp-revision
RUN ldconfig

# Worker for development: the same tools as `dev`; the source is mounted by compose.override.yaml.
# espeak-ng only generates the synthetic two-voice class of `make e2e` (scripts/two-voices.sh).
FROM inference AS worker-dev
ENV RUFF_NO_CACHE=true
RUN apt-get update \
    && apt-get install -y --no-install-recommends make espeak-ng \
    && rm -rf /var/lib/apt/lists/*
COPY requirements-dev.txt .
RUN pip install -r requirements-dev.txt -c constraints.txt \
    && python /usr/local/lib/coteach/check-constraints.py constraints.txt
COPY . .
CMD ["python", "-m", "app.worker"]

# Worker for production: only the application code, run by an unprivileged user. The models are
# read from the private volume of MODELS_DIR, prepared beforehand with `make models`.
FROM inference AS worker
COPY app ./app
RUN useradd --create-home --uid 10001 app \
    && mkdir -p data/audio data/work data/models \
    && chown -R app:app data \
    && chmod -R 700 data
USER app
CMD ["python", "-m", "app.worker"]
