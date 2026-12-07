"""The only module allowed to open network connections."""

import hashlib
import http.client
import urllib.error
import urllib.request
from collections.abc import Callable
from enum import StrEnum
from pathlib import Path

from celosia.ai.registry import ModelSpec

CHUNK_BYTES = 1 << 20
TIMEOUT_SECONDS = 30
NETWORK_ERRORS = (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError)


class DownloadProblem(StrEnum):
    HASH_MISMATCH = "download_hash_mismatch"
    TOO_LARGE = "download_too_large"
    NETWORK = "download_network"
    WRITE = "download_write"


class DownloadError(Exception):
    def __init__(self, problem: DownloadProblem) -> None:
        super().__init__(problem.value)
        self.problem = problem


def download(spec: ModelSpec, directory: Path, on_progress: Callable[[int], None]) -> Path:
    """Fetch a model, keeping it only if its size and SHA-256 match the pinned values."""
    target = directory / spec.filename
    partial = target.with_name(f"{target.name}.part")
    digest = hashlib.sha256()
    received = 0
    try:
        directory.mkdir(parents=True, exist_ok=True)
        with (
            urllib.request.urlopen(spec.url, timeout=TIMEOUT_SECONDS) as response,
            partial.open("wb") as out,
        ):
            while chunk := response.read(CHUNK_BYTES):
                received += len(chunk)
                if received > spec.size:
                    raise DownloadError(DownloadProblem.TOO_LARGE)
                digest.update(chunk)
                out.write(chunk)
                on_progress(len(chunk))
        if digest.hexdigest() != spec.sha256:
            raise DownloadError(DownloadProblem.HASH_MISMATCH)
        partial.replace(target)
    except NETWORK_ERRORS as exc:
        raise DownloadError(DownloadProblem.NETWORK) from exc
    except OSError as exc:
        raise DownloadError(DownloadProblem.WRITE) from exc
    finally:
        if partial.exists():
            partial.unlink()
    return target
