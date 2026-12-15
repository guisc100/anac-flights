"""Database connection for the ingestion scripts (settings come from the environment)."""

import os

import psycopg


def connect() -> psycopg.Connection:
    """Open a connection to the warehouse database.

    Inside Docker Compose the host is the service name and the port is the
    internal 5432; docker-compose.yml sets both for the ingestion service.
    """
    return psycopg.connect(
        host=os.environ.get("POSTGRES_HOST", "localhost"),
        port=int(os.environ.get("POSTGRES_PORT", "5432")),
        user=os.environ.get("POSTGRES_USER", "anac"),
        password=os.environ["POSTGRES_PASSWORD"],
        dbname=os.environ.get("POSTGRES_DB", "anac"),
    )
