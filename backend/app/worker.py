"""Download worker. Run with: python -m app.worker (from backend/)."""
from __future__ import annotations

import asyncio
import ipaddress
import json
import logging
import zipfile
import os
import re
import socket
import time
from pathlib import Path

from dotenv import load_dotenv
from urllib.parse import urlsplit

import httpx

from app.adapters.registry import adapter_registry
from app.adapters.ytdlp import register_enabled_ytdlp_adapters
from app.jobs import JobStore, backend_data_path
from app.quotas import QuotaService
from app.metrics import MetricsService

logging.basicConfig(level=os.getenv("AWRLOD_LOG_LEVEL", "INFO").upper(), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("awrlod.worker")

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
register_enabled_ytdlp_adapters()

_FILENAME_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def _record_metric(metric: str, platform: str = "all", dimension: str = "", value: int = 0) -> None:
    try:
        MetricsService.from_environment().record(metric, platform, dimension, value=value)
    except Exception:
        return


def _record_geo(country: str, city: str, kind: str, value: int = 1) -> None:
    """Record an aggregate geographic download count captured at job creation."""
    _record_metric("geo_country", kind, country, value=value)
    if city:
        _record_metric("geo_city", kind, f"{country}|{city}", value=value)


def _record_heartbeat(worker_id: str) -> None:
    try:
        MetricsService.from_environment().heartbeat(worker_id)
    except Exception:
        return


def _allowed_media_hosts() -> set[str]:
    return {host.strip().lower().rstrip(".") for host in os.getenv("AWRLOD_MEDIA_HOSTS", "").split(",") if host.strip()}


def _validate_media_url(url: str) -> None:
    parsed = urlsplit(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("unsafe_media_url") from exc
    if parsed.scheme != "https" or not host or parsed.username or parsed.password:
        raise ValueError("unsafe_media_url")
    if port not in (None, 443) or host not in _allowed_media_hosts():
        raise ValueError("media_host_not_allowed")
    # Production must additionally enforce outbound egress restrictions to prevent DNS rebinding.
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
    except OSError as exc:
        raise ValueError("media_dns_failed") from exc
    if not addresses or any(not ipaddress.ip_address(address).is_global for address in addresses):
        raise ValueError("unsafe_media_address")


def _safe_filename(name: str, job_id: str) -> str:
    leaf = Path(name or "video.mp4").name
    cleaned = _FILENAME_SAFE.sub("_", leaf).strip("._")[:120]
    return cleaned or f"{job_id}.mp4"


async def _download_asset(url: str, target: Path, max_bytes: int) -> tuple[int, str]:
    _validate_media_url(url)
    total = 0
    timeout = httpx.Timeout(connect=10, read=30, write=10, pool=10)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False, trust_env=False) as client:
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


async def _renew_lease(store: JobStore, job_id: str, worker_id: str, stop: asyncio.Event) -> None:
    while not stop.is_set():
        try:
            await asyncio.wait_for(stop.wait(), timeout=25)
        except TimeoutError:
            ok = await asyncio.to_thread(store.heartbeat, job_id, worker_id, now=time.time())
            if not ok:
                stop.set()
                return


async def _process_bulk_job(claimed, store: JobStore, worker_id: str, target: Path, max_bytes: int, max_seconds: int) -> tuple[int, str, str]:
    try:
        items = json.loads(claimed.canonical_url)
    except (TypeError, ValueError) as exc:
        raise ValueError("bulk_job_payload_invalid") from exc
    if not isinstance(items, list) or not 1 <= len(items) <= 8:
        raise ValueError("bulk_job_item_count_invalid")
    max_total = int(os.getenv("AWRLOD_MAX_BULK_DOWNLOAD_BYTES", str(2 * 1024 * 1024 * 1024)))
    max_job_seconds = int(os.getenv("AWRLOD_MAX_BULK_JOB_SECONDS", "3600"))
    if max_total < len(items) or max_bytes <= 0 or max_job_seconds <= 0:
        raise ValueError("bulk_limits_invalid")
    deadline = time.monotonic() + max_job_seconds
    concurrency = max(1, min(3, int(os.getenv("AWRLOD_BULK_CONCURRENCY", "2"))))
    semaphore = asyncio.Semaphore(concurrency)
    progress_values = [0] * len(items)
    progress_lock = asyncio.Lock()
    staging = target.parent / (claimed.id + "-bulk-" + str(claimed.attempts))
    staging.mkdir(mode=0o700, parents=True, exist_ok=False)
    try:
        async def download_item(index: int, item: dict) -> tuple[Path, str, int]:
            async with semaphore:
                remaining_seconds = int(deadline - time.monotonic())
                if remaining_seconds <= 0:
                    raise ValueError("bulk_download_timed_out")
                if (
                    not isinstance(item, dict)
                    or set(item) != {"url", "platform", "format_id", "height"}
                    or type(item["height"]) is not int
                    or not 0 <= item["height"] <= 16384
                ):
                    raise ValueError("bulk_job_payload_invalid")
                adapter = adapter_registry.get(str(item["platform"]))
                if adapter is None:
                    raise ValueError("platform_adapter_unavailable")
                item_target = staging / (str(index) + ".media")
                item_limit = min(max_bytes, max_total // len(items))
                native_downloader = getattr(adapter, "download_to_file", None)
                if callable(native_downloader):
                    async def report_item_progress(percent: int) -> None:
                        async with progress_lock:
                            progress_values[index] = max(0, min(99, int(percent)))
                            await asyncio.to_thread(store.update_bulk_progress, claimed.id, worker_id, progress_values, now=time.time())
                    size, _content_type, raw_name = await asyncio.wait_for(
                        native_downloader(str(item["url"]), str(item["format_id"]), item_target, item_limit, min(max_seconds, remaining_seconds), progress_callback=report_item_progress),
                        timeout=min(max_seconds + 30, remaining_seconds + 30),
                    )
                    filename = _safe_filename(raw_name, claimed.id + "-" + str(index + 1))
                else:
                    asset = await asyncio.wait_for(adapter.create_download_asset(str(item["url"]), str(item["format_id"])), timeout=30)
                    if asset.expires_at_epoch is not None and asset.expires_at_epoch <= int(time.time()):
                        raise ValueError("media_asset_expired")
                    filename = _safe_filename(asset.filename, claimed.id + "-" + str(index + 1))
                    size, _content_type = await asyncio.wait_for(_download_asset(asset.source_url, item_target, item_limit), timeout=min(max_seconds, remaining_seconds))
                if size <= 0 or size > item_limit:
                    raise ValueError("bulk_file_too_large")
                async with progress_lock:
                    progress_values[index] = 100
                    await asyncio.to_thread(store.update_bulk_progress, claimed.id, worker_id, progress_values, now=time.time())
                return item_target, filename, size

        tasks = [asyncio.create_task(download_item(index, item)) for index, item in enumerate(items)]
        try:
            results = await asyncio.gather(*tasks)
        except Exception:
            for task in tasks:
                if not task.done():
                    task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            raise
        total_bytes = sum(size for _path, _name, size in results)
        if total_bytes > max_total:
            raise ValueError("bulk_file_too_large")
        names: set[str] = set()
        archive_entries: list[tuple[Path, str]] = []
        for path, filename, _size in results:
            base_name, suffix = Path(filename).stem, Path(filename).suffix
            candidate = filename
            serial = 2
            while candidate.lower() in names:
                candidate = f"{base_name}_{serial}{suffix}"
                serial += 1
            names.add(candidate.lower())
            archive_entries.append((path, candidate))
        target.unlink(missing_ok=True)
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as archive:
            for path, archive_name in archive_entries:
                archive.write(path, arcname=archive_name)
        archive_size = target.stat().st_size
        if archive_size <= 0 or archive_size > max_total:
            raise ValueError("bulk_archive_too_large")
        return archive_size, "application/zip", "awrlod-downloads.zip"
    finally:
        import shutil
        shutil.rmtree(staging, ignore_errors=True)
async def process_one(store: JobStore, worker_id: str, quota_service: QuotaService) -> bool:
    claimed = store.claim_next(worker_id, now=time.time())
    if claimed is None:
        return False
    processing_started = time.monotonic()
    logger.info("Claimed download job %s for platform %s (attempt %s)", claimed.id, claimed.platform, claimed.attempts)
    temp_root = Path(backend_data_path("AWRLOD_TEMP_STORAGE", ".data/media"))
    temp_root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if os.name != "nt":
        os.chmod(temp_root, 0o700)
    target = temp_root / f"{claimed.id}.part"
    final_path = temp_root / f"{claimed.id}.media"
    target.unlink(missing_ok=True)
    stop_heartbeat = asyncio.Event()
    heartbeat_task = asyncio.create_task(_renew_lease(store, claimed.id, worker_id, stop_heartbeat))
    try:
        max_bytes = int(os.getenv("AWRLOD_MAX_DOWNLOAD_BYTES", str(1024 * 1024 * 1024)))
        max_job_seconds = int(os.getenv("AWRLOD_MAX_JOB_SECONDS", "900"))
        if claimed.platform == "__bulk__":
            size, content_type, raw_filename = await _process_bulk_job(claimed, store, worker_id, target, max_bytes, max_job_seconds)
            filename = _safe_filename(raw_filename, claimed.id)
        else:
            adapter = adapter_registry.get(claimed.platform)
            if adapter is None:
                raise ValueError("platform_adapter_unavailable")
            native_downloader = getattr(adapter, "download_to_file", None)
            if callable(native_downloader):
                async def report_progress(percent: int) -> None:
                    await asyncio.to_thread(store.update_progress, claimed.id, worker_id, percent, now=time.time())
                size, content_type, raw_filename = await asyncio.wait_for(
                    native_downloader(claimed.canonical_url, claimed.format_id, target, max_bytes, max_job_seconds, progress_callback=report_progress),
                    timeout=max_job_seconds + 30,
                )
                filename = _safe_filename(raw_filename, claimed.id)
            else:
                asset = await asyncio.wait_for(adapter.create_download_asset(claimed.canonical_url, claimed.format_id), timeout=30)
                if asset.expires_at_epoch is not None and asset.expires_at_epoch <= int(time.time()):
                    raise ValueError("media_asset_expired")
                filename = _safe_filename(asset.filename, claimed.id)
                size, content_type = await asyncio.wait_for(_download_asset(asset.source_url, target, max_bytes), timeout=max_job_seconds)
                if asset.expected_size_bytes is not None and size != asset.expected_size_bytes:
                    raise ValueError("media_size_mismatch")
        target.replace(final_path)
        if os.name != "nt":
            os.chmod(final_path, 0o600)
        completed = store.complete(claimed.id, worker_id, file_path=str(final_path), file_name=filename, content_type=content_type, file_size_bytes=size, now=time.time())
        if completed:
            logger.info("Completed download job %s in %.1fs (%s bytes)", claimed.id, time.monotonic() - processing_started, size)
            try:
                for reservation_id in claimed.quota_reservation_id.split(","):
                    if reservation_id:
                        await asyncio.to_thread(quota_service.complete_download, reservation_id)
            except Exception:
                pass
            elapsed_ms = min(86_400_000, int((time.monotonic() - processing_started) * 1000))
            if claimed.platform == "__bulk__":
                try:
                    completed_items = json.loads(claimed.canonical_url)
                except (TypeError, ValueError):
                    completed_items = []
                for item in completed_items:
                    if isinstance(item, dict):
                        height = item.get("height")
                        resolution = str(height) + "p" if type(height) is int and height > 0 else "unknown"
                        await asyncio.to_thread(_record_metric, "download_success", str(item.get("platform", "all")), resolution)
                await asyncio.to_thread(_record_metric, "download_processing_ms", "all", "bulk", elapsed_ms)
                if claimed.country and completed_items:
                    await asyncio.to_thread(_record_geo, claimed.country, claimed.city or "", "download", len(completed_items))
            else:
                height = claimed.selected_height
                resolution = str(height) + "p" if isinstance(height, int) and height > 0 else "unknown"
                await asyncio.to_thread(_record_metric, "download_success", claimed.platform, resolution)
                extension = Path(filename).suffix.lower().lstrip(".")
                if extension in {"mp4", "webm", "mkv", "mp3", "m4a", "mov", "avi"}:
                    await asyncio.to_thread(_record_metric, "download_format", claimed.platform, extension)
                await asyncio.to_thread(_record_metric, "download_processing_ms", "all", "single", elapsed_ms)
                if claimed.country:
                    await asyncio.to_thread(_record_geo, claimed.country, claimed.city or "", "download")
        else:
            final_path.unlink(missing_ok=True)
            store.fail(claimed.id, worker_id, "lease_lost", now=time.time())
    except Exception as exc:
        safe_code = str(exc) if isinstance(exc, ValueError) else "worker_processing_failed"
        logger.error("Download job %s failed: %s", claimed.id, safe_code)
        target.unlink(missing_ok=True)
        final_path.unlink(missing_ok=True)
        code = str(exc) if isinstance(exc, ValueError) else "worker_processing_failed"
        store.fail(claimed.id, worker_id, code, now=time.time())
        if store.get_status(claimed.id) == "failed":
            try:
                for reservation_id in claimed.quota_reservation_id.split(","):
                    if reservation_id:
                        await asyncio.to_thread(quota_service.release_download, reservation_id)
            except Exception:
                pass
            elapsed_ms = min(86_400_000, int((time.monotonic() - processing_started) * 1000))
            if claimed.platform == "__bulk__":
                try:
                    failed_items = json.loads(claimed.canonical_url)
                except (TypeError, ValueError):
                    failed_items = []
                for item in failed_items:
                    if isinstance(item, dict):
                        await asyncio.to_thread(_record_metric, "download_failure", str(item.get("platform", "all")), "failed")
                await asyncio.to_thread(_record_metric, "download_processing_ms", "all", "bulk", elapsed_ms)
            else:
                await asyncio.to_thread(_record_metric, "download_failure", claimed.platform, "failed")
                await asyncio.to_thread(_record_metric, "download_processing_ms", "all", "single", elapsed_ms)
    finally:
        stop_heartbeat.set()
        heartbeat_task.cancel()
        await asyncio.gather(heartbeat_task, return_exceptions=True)
    return True
def cleanup_expired_files(store: JobStore, quota_service: QuotaService) -> int:
    expired = store.cleanup_expired(now=time.time())
    root = Path(os.getenv("AWRLOD_TEMP_STORAGE", "backend/.data/media")).resolve()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if os.name != "nt":
        os.chmod(root, 0o700)
    removed = 0
    for raw_path, reservation_id in expired:
        if raw_path:
            unresolved = Path(raw_path)
            path = unresolved.resolve()
            if not unresolved.is_symlink() and path.parent == root and path.is_file():
                path.unlink(missing_ok=True)
                removed += 1
        try:
            for individual_id in reservation_id.split(","):
                if individual_id:
                    quota_service.release_download(individual_id)
        except Exception:
            # The expired job remains in the database and cleanup will retry.
            continue

    # Remove crash leftovers that were renamed before the job commit, or partial files
    # belonging to terminal jobs. Never touch files for queued/processing/completed jobs.
    active_ids = store.active_job_ids(now=time.time())
    for candidate in root.iterdir():
        if candidate.is_dir() and not candidate.is_symlink() and candidate.name.split("-bulk-", 1)[0] not in active_ids:
            import shutil
            shutil.rmtree(candidate, ignore_errors=True)
            removed += 1
        if (
            candidate.is_file()
            and not candidate.is_symlink()
            and candidate.suffix in {".part", ".media"}
            and candidate.stem not in active_ids
        ):
            candidate.unlink(missing_ok=True)
            removed += 1
    return removed


async def run_worker() -> None:
    store = JobStore.from_environment()
    quota_service = QuotaService.from_environment()
    worker_id = os.getenv("AWRLOD_WORKER_ID", f"worker-{os.getpid()}")
    logger.info("Awrlod download worker started (%s); database=%s", worker_id, store.database_path)
    poll_seconds = float(os.getenv("AWRLOD_WORKER_POLL_SECONDS", "2"))
    last_cleanup = 0.0
    last_heartbeat = 0.0
    while True:
        if time.time() - last_heartbeat >= 15:
            await asyncio.to_thread(_record_heartbeat, worker_id)
            last_heartbeat = time.time()
        if time.time() - last_cleanup >= 30:
            await asyncio.to_thread(cleanup_expired_files, store, quota_service)
            last_cleanup = time.time()
        try:
            did_work = await process_one(store, worker_id, quota_service)
        except Exception as exc:
            logger.error("Worker loop error: %s", type(exc).__name__)
            did_work = False
        if not did_work:
            await asyncio.sleep(poll_seconds)


if __name__ == "__main__":
    asyncio.run(run_worker())
