"""Authorized media extraction: yt-dlp for video streams, gallery-dl for post galleries.

No browser cookies, credentials, proxy rotation, geo bypass, or anti-bot bypass
are accepted. Provider availability remains an explicit deployment decision.
"""
from __future__ import annotations

import asyncio
import base64
import json
import mimetypes
import os
import re
import shutil
import signal
import sys
import tempfile
import time
import warnings
from pathlib import Path
from urllib.parse import urlsplit
from typing import Any, Awaitable, Callable

from app.adapters.base import DownloadAsset, MediaFormat, PlatformAdapter, VideoMetadata

_FORMAT_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
_TOKEN_RE = re.compile(r"^yd1_[A-Za-z0-9_-]{1,124}$")
_MP4_VIDEO_CODECS = ("avc1", "avc3", "h264", "hev1", "hvc1", "hevc", "av01", "mpeg4")
_MP4_AUDIO_CODECS = ("mp4a", "aac", "mp3", "ac3", "ec-3", "alac")
_EXTRACTOR_ALIASES = {
    "youtube": {"youtube"},
    "tiktok": {"tiktok"},
    "instagram": {"instagram"},
    "facebook": {"facebook"},
    "x": {"twitter", "x"},
}


def _number(value: Any) -> int | None:
    try:
        result = int(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if result > 0 else None


def _mp4_compatible(video_codec: Any, audio_codec: Any) -> bool:
    video = str(video_codec or "").lower()
    audio = str(audio_codec or "").lower()
    return video.startswith(_MP4_VIDEO_CODECS) and audio.startswith(_MP4_AUDIO_CODECS)


def _ffmpeg_binary() -> str | None:
    """Find FFmpeg from explicit config, PATH, or the bundled imageio binary."""
    configured = os.getenv("AWRLOD_FFMPEG_BINARY", "").strip()
    if configured:
        resolved = shutil.which(configured)
        if resolved:
            return resolved
        candidate = Path(configured).expanduser()
        if candidate.is_file():
            return str(candidate.resolve())

    system_binary = shutil.which("ffmpeg")
    if system_binary:
        return system_binary

    try:
        import imageio_ffmpeg
        bundled_binary = imageio_ffmpeg.get_ffmpeg_exe()
        if Path(bundled_binary).is_file():
            return bundled_binary
    except (ImportError, OSError, RuntimeError):
        pass
    return None


def _is_image_gallery_url(platform_id: str, url: str) -> bool:
    """Recognize URL shapes that are unambiguously image-first posts."""
    parsed = urlsplit(url)
    host = (parsed.hostname or "").lower().removeprefix("www.")
    path = parsed.path.lower()
    if platform_id == "tiktok":
        return host in {"tiktok.com", "m.tiktok.com"} and "/photo/" in path
    if platform_id == "facebook":
        return host in {"facebook.com", "m.facebook.com"} and (
            "/photo" in path or "/photos/" in path
        )
    return False


def _can_fallback_to_gallery(platform_id: str, url: str) -> bool:
    """Allow photo-only post fallback without misrouting video posts."""
    parsed = urlsplit(url)
    host = (parsed.hostname or "").lower().removeprefix("www.")
    path = parsed.path.lower()
    if platform_id == "instagram":
        return host == "instagram.com" and (
            path.startswith("/p/") or path.startswith("/reel/") or path.startswith("/tv/")
        )
    if platform_id == "x":
        return host in {"x.com", "twitter.com"} and bool(re.search(r"/status/\d+", path))
    if platform_id == "facebook":
        return host in {"facebook.com", "m.facebook.com"} and (
            "/posts/" in path or "/permalink.php" in path or "/photo" in path or "/photos/" in path
        )
    return False


def _gallery_metadata(platform_id: str, url: str) -> VideoMetadata:
    parsed = urlsplit(url)
    creator_match = re.search(r"/@([^/]+)/", parsed.path)
    creator = creator_match.group(1) if creator_match else None
    return VideoMetadata(
        platform=platform_id,
        source_id=_gallery_source_id(url),
        title=f"{platform_id.upper()} media post",
        thumbnail_url=None,
        duration_seconds=None,
        creator_name=creator,
    )

def _gallery_source_id(url: str) -> str:
    parts = [part for part in urlsplit(url).path.split("/") if part]
    return re.sub(r"[^A-Za-z0-9._-]", "", parts[-1] if parts else "post")[:256] or "post"


def _gallery_format(platform_id: str = "") -> MediaFormat:
    return MediaFormat(
        format_id=_format_token("gallery", None),
        container="mp4",
        video_codec="h264",
        audio_codec="aac" if platform_id == "tiktok" else None,
        width=1080,
        height=1920,
        bitrate_kbps=None,
        file_size_bytes=None,
        has_video=True,
        has_audio=platform_id == "tiktok",
    )


def _format_token(video_id: str, audio_id: str | None) -> str:
    if not _FORMAT_ID_RE.fullmatch(video_id):
        raise ValueError("unsupported_format_id")
    if audio_id is not None and not _FORMAT_ID_RE.fullmatch(audio_id):
        raise ValueError("unsupported_format_id")
    payload = json.dumps([video_id, audio_id], separators=(",", ":")).encode()
    token = "yd1_" + base64.urlsafe_b64encode(payload).decode().rstrip("=")
    if len(token) > 128:
        raise ValueError("unsupported_format_id")
    return token


def _decode_format_token(token: str) -> tuple[str, str | None]:
    if not _TOKEN_RE.fullmatch(token):
        raise ValueError("invalid_format")
    encoded = token[4:]
    try:
        raw = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
        value = json.loads(raw)
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("invalid_format") from exc
    if (
        not isinstance(value, list) or len(value) != 2
        or not isinstance(value[0], str)
        or (value[1] is not None and not isinstance(value[1], str))
        or not _FORMAT_ID_RE.fullmatch(value[0])
        or (value[1] is not None and not _FORMAT_ID_RE.fullmatch(value[1]))
    ):
        raise ValueError("invalid_format")
    return value[0], value[1]


class YtDlpAdapter(PlatformAdapter):
    """One yt-dlp instance bound to one allow-listed platform."""

    def __init__(self, platform_id: str) -> None:
        if platform_id not in _EXTRACTOR_ALIASES:
            raise ValueError("Unsupported yt-dlp platform.")
        self.platform_id = platform_id
        self.display_name = platform_id
        self._cache: dict[str, tuple[float, dict[str, Any]]] = {}
        self._cache_lock = asyncio.Lock()
        self._cache_ttl = 45

    @staticmethod
    def _ydl_options() -> dict[str, Any]:
        return {
            "quiet": True,
            "no_warnings": True,
            "no_color": True,
            "ignoreconfig": True,
            "noplaylist": True,
            "extract_flat": False,
            "skip_download": True,
            "cachedir": False,
            "socket_timeout": 12,
            "retries": 1,
            "fragment_retries": 1,
            "extractor_retries": 1,
            "geo_bypass": False,
            # Node is installed in the production image, but yt-dlp does not
            # enable it by default. Enable it for YouTube's EJS challenge solver.
            "js_runtimes": {"node": {}},
            "ignoreerrors": False,
        }

    def _extract_sync(self, url: str) -> dict[str, Any]:
        try:
            import yt_dlp
        except ImportError as exc:
            raise RuntimeError("yt_dlp_not_installed") from exc

        with yt_dlp.YoutubeDL(self._ydl_options()) as ydl:
            info = ydl.extract_info(url, download=False)
        if not isinstance(info, dict) or info.get("_type") in {"playlist", "multi_video"}:
            raise ValueError("single_video_required")
        entries = info.get("entries")
        if entries:
            raise ValueError("single_video_required")
        extractor = str(info.get("extractor_key") or info.get("extractor") or "").lower()
        if extractor not in _EXTRACTOR_ALIASES[self.platform_id]:
            raise ValueError("provider_mismatch")
        return info

    async def _get_info(self, url: str) -> dict[str, Any]:
        cached = self._cache.get(url)
        now = time.monotonic()
        if cached and now - cached[0] < self._cache_ttl:
            return cached[1]
        async with self._cache_lock:
            cached = self._cache.get(url)
            now = time.monotonic()
            if cached and now - cached[0] < self._cache_ttl:
                return cached[1]
            info = await asyncio.to_thread(self._extract_sync, url)
            self._cache[url] = (time.monotonic(), info)
            if len(self._cache) > 32:
                oldest = sorted(self._cache, key=lambda key: self._cache[key][0])[:16]
                for key in oldest:
                    self._cache.pop(key, None)
            return info

    @staticmethod
    def _build_formats(info: dict[str, Any]) -> list[tuple[MediaFormat, str, str | None]]:
        raw_formats = info.get("formats")
        if not isinstance(raw_formats, list):
            raw_formats = []
        formats = [
            item for item in raw_formats
            if isinstance(item, dict) and not item.get("has_drm")
        ]
        audio_formats = [
            item for item in formats
            if item.get("vcodec") == "none"
            and item.get("acodec") not in (None, "none")
            and isinstance(item.get("format_id"), str)
            and _FORMAT_ID_RE.fullmatch(item["format_id"])
        ]
        best_audio = max(
            audio_formats,
            key=lambda item: float(item.get("abr") or item.get("tbr") or 0),
            default=None,
        )
        ffmpeg_available = _ffmpeg_binary() is not None
        selected: dict[tuple[int | None, str], tuple[MediaFormat, str, str | None, float]] = {}

        for video in formats:
            video_id = video.get("format_id")
            if not isinstance(video_id, str) or not _FORMAT_ID_RE.fullmatch(video_id):
                continue
            if video.get("vcodec") in (None, "none"):
                continue
            audio_id: str | None = None
            audio_codec = video.get("acodec")
            audio_size = None
            selected_audio = None
            if audio_codec in (None, "none"):
                if best_audio is None or not ffmpeg_available:
                    continue
                compatible_audio = [
                    item for item in audio_formats
                    if _mp4_compatible(video.get("vcodec"), item.get("acodec"))
                ]
                selected_audio = max(
                    compatible_audio or audio_formats,
                    key=lambda item: float(item.get("abr") or item.get("tbr") or 0),
                )
                audio_id = selected_audio["format_id"]
                audio_codec = selected_audio.get("acodec")
                audio_size = _number(selected_audio.get("filesize")) or _number(selected_audio.get("filesize_approx"))
            height = _number(video.get("height"))
            width = _number(video.get("width"))
            ext = str(video.get("ext") or "mkv").lower()
            if not re.fullmatch(r"[a-z0-9]{1,8}", ext):
                ext = "mkv"
            mp4_compatible = _mp4_compatible(video.get("vcodec"), audio_codec)
            if mp4_compatible and (ext == "mp4" or ffmpeg_available):
                output_container = "mp4"
            elif ext == "mkv":
                output_container = "mkv"
            elif ffmpeg_available:
                # Remux incompatible or non-MP4 sources into the MKV fallback.
                output_container = "mkv"
            else:
                # Never advertise a WebM or incompatible source as an MKV file.
                continue
            try:
                token = _format_token(video_id, audio_id)
            except ValueError:
                continue
            video_size = _number(video.get("filesize")) or _number(video.get("filesize_approx"))
            total_size = video_size + audio_size if video_size is not None and audio_size is not None else video_size
            media_format = MediaFormat(
                format_id=token,
                container=output_container,
                video_codec=str(video.get("vcodec") or "") or None,
                audio_codec=str(audio_codec or "") or None,
                width=width,
                height=height,
                bitrate_kbps=_number(video.get("tbr")) or _number(video.get("vbr")),
                file_size_bytes=total_size,
                has_video=True,
                has_audio=True,
            )
            score = float(video.get("tbr") or video.get("vbr") or 0)
            if audio_id and selected_audio:
                score += float(selected_audio.get("abr") or selected_audio.get("tbr") or 0)
            key = (height, output_container)
            current = selected.get(key)
            if current is None or score > current[3]:
                selected[key] = (media_format, video_id, audio_id, score)

        result = [item[:3] for item in selected.values()]
        # Prefer MP4 options across the list; MKV remains available as fallback.
        result.sort(
            key=lambda item: (
                item[0].container == "mp4",
                item[0].height or 0,
                item[0].bitrate_kbps or 0,
            ),
            reverse=True,
        )
        return result

    async def get_metadata(self, canonical_url: str) -> VideoMetadata:
        if _is_image_gallery_url(self.platform_id, canonical_url):
            return _gallery_metadata(self.platform_id, canonical_url)
        try:
            info = await self._get_info(canonical_url)
        except Exception:
            if _can_fallback_to_gallery(self.platform_id, canonical_url):
                return _gallery_metadata(self.platform_id, canonical_url)
            raise
        source_id = str(info.get("id") or "")
        title = str(info.get("title") or "").strip()
        if not source_id or not title:
            raise ValueError("metadata_incomplete")
        duration = _number(info.get("duration"))
        thumbnail = info.get("thumbnail")
        if not isinstance(thumbnail, str) or not thumbnail.startswith(("https://", "http://")):
            thumbnail = None
        thumbnail_width = None
        thumbnail_height = None
        thumbnail_candidates = [
            item for item in info.get("thumbnails", [])
            if isinstance(item, dict)
            and isinstance(item.get("url"), str)
            and item["url"].startswith(("https://", "http://"))
            and _number(item.get("width"))
            and _number(item.get("height"))
        ] if isinstance(info.get("thumbnails"), list) else []
        if thumbnail_candidates:
            best_thumbnail = max(
                thumbnail_candidates,
                key=lambda item: (
                    _number(item.get("width")) or 0
                ) * (
                    _number(item.get("height")) or 0
                ),
            )
            thumbnail = best_thumbnail["url"]
            thumbnail_width = _number(best_thumbnail.get("width"))
            thumbnail_height = _number(best_thumbnail.get("height"))
        creator = info.get("uploader") or info.get("channel")
        return VideoMetadata(
            platform=self.platform_id,
            source_id=source_id[:256],
            title=title[:1000],
            thumbnail_url=thumbnail,
            duration_seconds=duration,
            creator_name=str(creator)[:256] if creator else None,
            thumbnail_width=thumbnail_width,
            thumbnail_height=thumbnail_height,
        )

    async def get_formats(self, canonical_url: str) -> list[MediaFormat]:
        if _is_image_gallery_url(self.platform_id, canonical_url):
            return [_gallery_format(self.platform_id)]
        try:
            info = await self._get_info(canonical_url)
            formats = [item[0] for item in self._build_formats(info)]
        except Exception:
            if _can_fallback_to_gallery(self.platform_id, canonical_url):
                return [_gallery_format(self.platform_id)]
            raise
        if not formats and _can_fallback_to_gallery(self.platform_id, canonical_url):
            return [_gallery_format(self.platform_id)]
        return formats

    async def create_download_asset(self, canonical_url: str, format_id: str) -> DownloadAsset:
        # yt-dlp downloads and merges into a private job file; it does not expose a
        # reusable CDN URL because provider URLs can be signed and IP-bound.
        raise NotImplementedError("Use download_to_file for yt-dlp jobs.")

    async def download_to_file(
        self,
        canonical_url: str,
        format_id: str,
        target: Path,
        max_bytes: int,
        max_seconds: int,
        progress_callback: Callable[[int], Awaitable[None]] | None = None,
    ) -> tuple[int, str, str]:
        if format_id == _gallery_format().format_id:
            if not (
                _is_image_gallery_url(self.platform_id, canonical_url)
                or _can_fallback_to_gallery(self.platform_id, canonical_url)
            ):
                raise ValueError("format_no_longer_available")
            return await self._download_gallery_to_file(
                canonical_url, target, max_bytes, max_seconds, progress_callback
            )
        if _is_image_gallery_url(self.platform_id, canonical_url):
            raise ValueError("format_no_longer_available")
        info = await self._get_info(canonical_url)
        choices = self._build_formats(info)
        selected = next((item for item in choices if item[0].format_id == format_id), None)
        if selected is None:
            raise ValueError("format_no_longer_available")
        media_format, video_id, audio_id = selected
        selector = video_id + (f"+{audio_id}" if audio_id else "")
        source_video = next(
            (item for item in info.get("formats", []) if isinstance(item, dict) and item.get("format_id") == video_id),
            {},
        )
        source_ext = str(source_video.get("ext") or "").lower()

        ffmpeg_binary = _ffmpeg_binary()
        if audio_id and not ffmpeg_binary:
            raise ValueError("ffmpeg_unavailable")

        workdir = Path(tempfile.mkdtemp(prefix=f"{target.stem}-", dir=target.parent))
        output_template = str(workdir / "%(id)s.%(ext)s")
        command = [
            sys.executable, "-m", "yt_dlp",
            "--ignore-config",
            "--no-playlist",
            "--no-warnings",
            "--progress",
            "--newline",
            "--progress-template", "download:AW_PROGRESS:%(info.format_id)s|%(progress._percent)s",
            "--no-cache-dir",
            "--no-overwrites",
            "--no-continue",
            "--restrict-filenames",
            "--socket-timeout", "12",
            "--retries", "1",
            "--fragment-retries", "1",
            "--extractor-retries", "1",
            "--js-runtimes", "node",
            "--max-filesize", str(max_bytes),
            "--format", selector,
            "--merge-output-format", media_format.container,
            "--output", output_template,
        ]
        if ffmpeg_binary:
            command.extend(["--ffmpeg-location", ffmpeg_binary])
        if not audio_id and source_ext != media_format.container:
            if not ffmpeg_binary:
                raise ValueError("ffmpeg_unavailable")
            command.extend(["--remux-video", media_format.container])
        command.append(canonical_url)

        environment = os.environ.copy()
        for key in (
            "PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PYTHONINSPECT",
            "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
            "http_proxy", "https_proxy", "all_proxy", "no_proxy",
        ):
            environment.pop(key, None)
        environment["PYTHONNOUSERSITE"] = "1"

        process = None
        try:
            process = await asyncio.create_subprocess_exec(
                *command,
                cwd=str(workdir),
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.PIPE,
                env=environment,
                start_new_session=(os.name != "nt"),
            )
            stderr_tail = bytearray()
            stderr_limit = 256 * 1024
            expected_streams = {video_id}
            if audio_id:
                expected_streams.add(audio_id)
            stream_weights: dict[str, float] = {}
            for stream_id in expected_streams:
                stream_info = next(
                    (item for item in info.get("formats", []) if isinstance(item, dict) and item.get("format_id") == stream_id),
                    {},
                )
                raw_size = stream_info.get("filesize") or stream_info.get("filesize_approx")
                stream_weights[stream_id] = (
                    float(raw_size) if type(raw_size) in (int, float) and raw_size > 0 else 1.0
                )
            total_stream_weight = sum(stream_weights.values())
            stream_progress: dict[str, float] = {}
            last_progress = -1

            async def read_progress() -> None:
                nonlocal last_progress
                if process is None or process.stderr is None:
                    return
                while True:
                    line = await process.stderr.readline()
                    if not line:
                        return
                    stderr_tail.extend(line)
                    if len(stderr_tail) > stderr_limit:
                        del stderr_tail[:-stderr_limit]
                    match = re.search(rb"AW_PROGRESS:([A-Za-z0-9._-]+)\|([0-9]+(?:\.[0-9]+)?)", line)
                    if match and progress_callback is not None:
                        stream_id = match.group(1).decode("ascii", errors="ignore")
                        percent_value = float(match.group(2))
                        if stream_id in expected_streams and 0 <= percent_value <= 100:
                            stream_progress[stream_id] = percent_value
                            # Combine independent streams by their known file sizes.
                            # If a provider omits a size, that stream receives equal weight.
                            downloaded_weight = sum(
                                stream_weights[key] * stream_progress.get(key, 0.0) / 100
                                for key in expected_streams
                            )
                            percent = max(0, min(99, int(downloaded_weight / total_stream_weight * 100)))
                            if percent > last_progress:
                                last_progress = percent
                                await progress_callback(percent)

            try:
                await asyncio.wait_for(
                    asyncio.gather(read_progress(), process.wait()), timeout=max_seconds
                )
                stderr = bytes(stderr_tail)
            except TimeoutError as exc:
                if os.name != "nt":
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                else:
                    process.kill()
                await process.communicate()
                raise ValueError("download_timed_out") from exc
            if process.returncode != 0:
                message = (stderr or b"").decode("utf-8", errors="replace").lower()
                if "ffmpeg" in message:
                    raise ValueError("ffmpeg_processing_failed")
                if "too large" in message or "max-filesize" in message:
                    raise ValueError("media_file_too_large")
                raise ValueError("provider_download_failed")

            outputs = [
                item for item in workdir.iterdir()
                if item.is_file() and not item.is_symlink()
                and not item.name.endswith((".part", ".ytdl", ".temp"))
            ]
            if len(outputs) != 1:
                raise ValueError("download_output_invalid")
            output = outputs[0]
            size = output.stat().st_size
            if size <= 0:
                raise ValueError("empty_media_file")
            if size > max_bytes:
                raise ValueError("media_file_too_large")
            filename = output.name
            content_type = mimetypes.guess_type(filename)[0] or (
                "video/x-matroska" if output.suffix.lower() == ".mkv"
                else "application/octet-stream"
            )
            output.replace(target)
            return size, content_type, filename
        finally:
            if process is not None and process.returncode is None:
                if os.name != "nt":
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                else:
                    process.kill()
                await process.communicate()
            shutil.rmtree(workdir, ignore_errors=True)

    async def _download_gallery_to_file(
        self,
        canonical_url: str,
        target: Path,
        max_bytes: int,
        max_seconds: int,
        progress_callback: Callable[[int], Awaitable[None]] | None = None,
    ) -> tuple[int, str, str]:
        """Render gallery images into one MP4, merging TikTok photo-post audio when available."""
        workdir = Path(tempfile.mkdtemp(prefix=f"{target.stem}-gallery-", dir=target.parent))
        output_dir = workdir / "files"
        output_dir.mkdir(mode=0o700)
        environment = os.environ.copy()
        for key in (
            "PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PYTHONINSPECT",
            "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
            "http_proxy", "https_proxy", "all_proxy", "no_proxy",
        ):
            environment.pop(key, None)
        environment["PYTHONNOUSERSITE"] = "1"
        environment["HOME"] = str(workdir)
        environment["XDG_CONFIG_HOME"] = str(workdir / "config")
        processes: list[asyncio.subprocess.Process] = []

        async def run_command(command: list[str], timeout: int) -> None:
            process = await asyncio.create_subprocess_exec(
                *command, cwd=str(workdir),
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
                env=environment,
                start_new_session=(os.name != "nt"),
            )
            processes.append(process)
            try:
                await asyncio.wait_for(process.wait(), timeout=timeout)
            except TimeoutError as exc:
                if os.name != "nt":
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                else:
                    process.kill()
                await process.communicate()
                raise ValueError("download_timed_out") from exc
            if process.returncode != 0:
                raise ValueError("media_processing_failed")

        try:
            gallery_command = [
                sys.executable, "-m", "gallery_dl",
                "--no-input",
                "--destination", str(output_dir),
                "--filename", "{num:>03}.{extension}",
                "--restrict-filenames", "ascii",
                canonical_url,
            ]
            await run_command(gallery_command, max_seconds)
            images = sorted(
                path for path in output_dir.rglob("*")
                if path.is_file() and not path.is_symlink()
                and path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
            )
            if not images or len(images) > 100:
                raise ValueError("gallery_output_invalid")
            total = sum(path.stat().st_size for path in images)
            if total <= 0 or total > max_bytes:
                raise ValueError("media_file_too_large")

            audio_path: Path | None = None
            audio_duration: float | None = None
            if self.platform_id == "tiktok":
                parsed = urlsplit(canonical_url)
                photo_path = re.sub(r"/photo/(\d+)", r"/video/\1", parsed.path, count=1)
                audio_url = parsed._replace(path=photo_path).geturl()
                try:
                    audio_info = await self._get_info(audio_url)
                    audio_formats = [
                        item for item in audio_info.get("formats", [])
                        if isinstance(item, dict)
                        and item.get("vcodec") == "none"
                        and item.get("acodec") not in (None, "none")
                        and not item.get("has_drm")
                    ]
                    if audio_formats:
                        audio_duration = _number(audio_info.get("duration"))
                        audio_template = str(workdir / "sound.%(ext)s")
                        audio_command = [
                            sys.executable, "-m", "yt_dlp",
                            "--ignore-config", "--no-playlist", "--no-warnings",
                            "--no-cache-dir", "--no-overwrites", "--no-continue",
                            "--socket-timeout", "12", "--retries", "1",
                            "--fragment-retries", "1", "--js-runtimes", "node",
                            "--format", "bestaudio",
                            "--max-filesize", str(max_bytes - total),
                            "--output", audio_template, audio_url,
                        ]
                        await run_command(audio_command, max_seconds)
                        audio_files = [
                            path for path in workdir.glob("sound.*")
                            if path.is_file() and not path.is_symlink()
                        ]
                        if audio_files:
                            audio_path = audio_files[0]
                            total += audio_path.stat().st_size
                            if total > max_bytes:
                                raise ValueError("media_file_too_large")
                except ValueError:
                    raise
                except Exception:
                    # Some photo posts have no downloadable sound track.
                    audio_path = None

            ffmpeg = _ffmpeg_binary()
            if not ffmpeg:
                raise ValueError("ffmpeg_unavailable")
            concat_file = workdir / "slides.txt"
            slide_duration = (
                max(0.5, float(audio_duration) / len(images))
                if audio_path and audio_duration
                else 3.0
            )
            with concat_file.open("w", encoding="utf-8") as stream:
                for image in images:
                    safe_name = image.relative_to(workdir).as_posix().replace("'", "'\\''")
                    stream.write(f"file '{safe_name}'\n")
                    stream.write(f"duration {slide_duration:.4f}\n")
                last_name = images[-1].relative_to(workdir).as_posix().replace("'", "'\\''")
                stream.write(f"file '{last_name}'\n")

            command = [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-f", "concat", "-safe", "0", "-i", str(concat_file),
            ]
            if audio_path:
                command += ["-i", str(audio_path)]
            command += [
                "-map", "0:v:0",
            ]
            if audio_path:
                command += ["-map", "1:a:0"]
            command += [
                "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,"
                       "pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1",
                "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p",
            ]
            if audio_path:
                command += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
            else:
                command += ["-an"]
            command += ["-movflags", "+faststart", "-t", str(max_seconds), "-f", "mp4", str(target)]
            await run_command(command, max_seconds)

            output_size = target.stat().st_size if target.exists() else 0
            if output_size <= 0 or output_size > max_bytes:
                target.unlink(missing_ok=True)
                raise ValueError("media_file_too_large" if output_size > max_bytes else "empty_media_file")
            if progress_callback is not None:
                await progress_callback(99)
            return output_size, "video/mp4", f"{_gallery_source_id(canonical_url)}.mp4"
        finally:
            for process in processes:
                if process.returncode is None:
                    if os.name != "nt":
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                    else:
                        process.kill()
                    await process.communicate()
            shutil.rmtree(workdir, ignore_errors=True)

    async def close(self) -> None:
        self._cache.clear()


def register_enabled_ytdlp_adapters() -> tuple[str, ...]:
    """Register only platform IDs explicitly enabled by the deployment."""
    from app.adapters.registry import adapter_registry

    configured = {
        item.strip().lower()
        for item in os.getenv("AWRLOD_YTDLP_ENABLED_PLATFORMS", "").split(",")
        if item.strip()
    }
    unknown = configured.difference(_EXTRACTOR_ALIASES)
    if unknown:
        raise ValueError("Unknown yt-dlp platform IDs: " + ", ".join(sorted(unknown)))
    if "youtube" in configured and os.getenv("AWRLOD_YOUTUBE_WRITTEN_APPROVAL", "").strip().lower() != "true":
        configured.remove("youtube")
        warnings.warn(
            "YouTube yt-dlp integration remains disabled. Set "
            "AWRLOD_YOUTUBE_WRITTEN_APPROVAL=true only after obtaining prior "
            "written approval for this download service.",
            RuntimeWarning,
            stacklevel=2,
        )
    registered: list[str] = []
    for platform_id in sorted(configured):
        if not adapter_registry.is_available(platform_id):
            adapter_registry.register(YtDlpAdapter(platform_id))
        registered.append(platform_id)
    return tuple(registered)
