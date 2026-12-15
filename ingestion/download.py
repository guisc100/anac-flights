"""Download helper shared by the ANAC download scripts."""

import os
from pathlib import Path

import requests

TIMEOUT_SECONDS = 60
CHUNK_BYTES = 1024 * 1024


def data_dir() -> Path:
    """Root folder for downloaded files (mounted at /data in Docker, ignored by Git)."""
    return Path(os.environ.get("DATA_DIR", "data"))


def download_file(url: str, destination: Path, force: bool = False) -> tuple[int, bool]:
    """Download url to destination. Returns (size in bytes, whether a download happened).

    ANAC republishes the monthly files, so "the file exists" is not enough to skip:
    the download is skipped only when the local size equals the remote size.
    The file is written to a .part file first, so a failed download never leaves
    a half-written file under the final name.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)

    with requests.Session() as session:
        head = session.head(url, allow_redirects=True, timeout=TIMEOUT_SECONDS)
        if head.status_code == 404:
            raise FileNotFoundError(f"Not published on the ANAC portal (HTTP 404): {url}")
        head.raise_for_status()
        remote_size = int(head.headers.get("Content-Length", -1))

        if destination.exists() and not force and destination.stat().st_size == remote_size:
            return remote_size, False

        partial = destination.with_name(destination.name + ".part")
        with session.get(url, stream=True, timeout=TIMEOUT_SECONDS) as response:
            response.raise_for_status()
            with open(partial, "wb") as handle:
                for chunk in response.iter_content(chunk_size=CHUNK_BYTES):
                    handle.write(chunk)
        os.replace(partial, destination)

    return destination.stat().st_size, True
