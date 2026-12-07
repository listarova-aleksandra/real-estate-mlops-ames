#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -f .env ]; then
  echo 'Copy .env.example to .env and set the four local credentials first.' >&2
  exit 1
fi
mkdir -p results data/raw models
if [ ! -d .git ]; then git init -b main; fi
docker compose build
docker compose up -d postgres minio mlflow airflow-webserver airflow-scheduler
docker compose run --rm --no-deps airflow-init airflow dags test ames_etl 2024-01-01 > results/local-airflow.log 2>&1
# The exit status of dags test alone is not sufficient: verify both tasks below.
docker compose run --rm trainer python scripts/check_airflow.py
docker compose run --rm trainer python scripts/setup_dvc.py
docker compose run --rm trainer python scripts/wait_mlflow.py
docker compose run --rm trainer dvc repro
docker compose run --rm trainer dvc push
docker compose up -d api
docker compose restart api
docker compose run --rm trainer python scripts/demo.py
docker compose run --rm trainer python scripts/verify_stack.py
