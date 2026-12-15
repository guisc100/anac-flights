# Python image for the ingestion scripts (download and raw load).
FROM python:3.12-slim

RUN pip install --no-cache-dir "requests>=2.32,<3" "psycopg[binary]>=3.2,<4"

WORKDIR /app
