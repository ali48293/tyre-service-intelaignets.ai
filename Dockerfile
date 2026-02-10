# ---------- Builder ----------
FROM python:3.10-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_SYSTEM_PYTHON=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

COPY requirements.txt .

# create venv (seed pip) + install deps
RUN uv venv /opt/venv --seed && \
    /opt/venv/bin/python -m pip install --no-cache-dir -r requirements.txt

# ---------- Runtime ----------
FROM python:3.10-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    libsm6 \
    libxrender1 \
    libxext6 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY app ./app

EXPOSE 50051

CMD ["/opt/venv/bin/python", "-m", "app.grpc_server"]

# sudo docker build -f Dockerfile -t tyre-grpc .
# sudo docker run -p 50051:50051 --env-file .env --name tyre-grpc-server tyre-grpc
