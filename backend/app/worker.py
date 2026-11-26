"""Download worker. Run with: python -m app.worker (from backend/)."""
from __future__ import annotations

import asyncio
import ipaddress
import mimetypes
import os
import re
import socket
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from app.adapters.registry import adapter_registry
from app.jobs import JobStore


_FILENAME_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def _allowed_media_hosts() -> set[str]:
    return {
        host.strip().lower().rstrip(".")
        for host in os.getenv("AWRLOD_MEDIA_HOSTS", "").split(",")
        if host.strip()
    }


def _validate_media_url(url: str) -> str:
    parsed = urlsplit(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.scheme != "https" or not host or parsed.username or parsed.password:
        raise ValueError("unsafe_media_url")
    if parsed.port not in (None, 443) or host not in _allowed_media_hosts():
        raise ValueError("media_host_not_allowed")
    # Reject private, loopback, link-local, reserved, and multicast DNS answers.
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
    except OSError as exc:
        raise ValueError("media_dns_failed") from exc
    if not addresses or any(not ipaddress.ip_address(address).is_global for address in addresses):
        raise ValueError("unsafe_media_address")
    return host


def _safe_filename(name: str, job_id: str) -> str:
    leaf = Path(name or "video.mp4").name
    cleaned = _FILENAME_SAFE.sub("_", leaf).strip("._")[:120]
    return cleaned or f"{job_id}.mp4"


async def _download_asset(url: str, target: Path, max_bytes: int) -> tuple[int, str]:
    _validate_media_url(url)
    total = 0
    timeout = httpx.Timeout(connect=10, read=30, write=10, pool=10)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
        async with client.stream("GET", url, headers={"Accept": "video/*,audio/*,application/octet-stream"}) as response:
            if response.status_code != 200:
                raise ValueError("media_source_unavailable")
            content_length = response.headers.get("content-length")
            if content_length and int(content_length) > max_bytes:
                raise ValueError("media_file_too_large")
            content_type = response.headers.get("content-type", "application/octet-stream").split(";", 1)[0].strip()
            if not (content_type.startswith("video/") or content_type.startswith("audio/") or content_type == "application/octet-stream"):
                raise ValueError("unsupported_media_type")
            with target.open("xb") as output:
                async for chunk in response.aiter_bytes(1024 * 256):
                    total += len(chunk)
                    if total > max_bytes:
                        raise ValueError("media_file_too_large")
                    output.write(chunk)
    if total == 0:
        raise ValueError("empty_media_file")
    return total, content_type


async def process_one(store: JobStore, worker_id: str) -> bool:
    claimed = store.claim_next(worker_id, now=time.time())
    if claimed is None:
        return False
    temp_root = Path(os.getenv("AWRLOD_TEMP_STORAGE", "backend/.data/media")).resolve()
    temp_root.mkdir(parents=True, exist_ok=True)
    target = temp_root / f"{claimed.id}.part"
    final_path = temp_root / f"{claimed.id}.media"
    try:
        adapter = adapter_registry.get(claimed.platform)
        if adapter is None:
            raise ValueError("platform_adapter_unavailable")
        asset = await adapter.create_download_asset(claimed.canonical_url, claimed.format_id)
        filename = _safe_filename(asset.filename, claimed.id)
        max_bytes = int(os.getenv("AWRLOD_MAX_DOWNLOAD_BYTES", str(1024 * 1024 * 1024)))
        size, content_type = await _download_asset(asset.source_url, target, max_bytes)
        target.replace(final_path)
        completed = store.complete(
            claimed.id, worker_id, file_path=str(final_path), file_name=filename,
            content_type=asset.content_type or content_type, file_size_bytes=size,
            now=time.time(),
        )
        if not completed:
            final_path.unlink(missing_ok=True)
            store.fail(claimed.id, worker_id, "lease_lost", now=time.time())
    except Exception as exc:
        target.unlink(missing_ok=True)
        final_path.unlink(missing_ok=True)
        code = str(exc) if isinstance(exc, ValueError) else "worker_processing_failed"
        store.fail(claimed.id, worker_id, code, now=time.time())
    return True


async def run_worker() -> None:
    store = JobStore.from_environment()
    worker_id = os.getenv("AWRLOD_WORKER_ID", f"worker-{os.getpid()}")
    poll_seconds = float(os.getenv("AWRLOD_WORKER_POLL_SECONDS", "2"))
    while True:
        did_work = await process_one(store, worker_id)
        if not did_work:
            await asyncio.sleep(poll_seconds)


if __name__ == "__main__":
    asyncio.run(run_worker())
