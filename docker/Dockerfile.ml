FROM python:3.11-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends git libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
COPY requirements.txt requirements-lock.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt -c /tmp/requirements-lock.txt
ENV PYTHONPATH=/workspace PYTHONUNBUFFERED=1
