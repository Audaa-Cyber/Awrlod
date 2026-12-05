import asyncio
import sys
import types
from pathlib import Path

import pytest

from app.adapters.ytdlp import (
    YtDlpAdapter,
    _decode_format_token,
    _format_token,
)


def sample_info():
    return {
        "id": "sample123",
        "title": "Authorized sample",
        "thumbnail": "https://cdn.example.test/thumb.jpg",
        "duration": 95,
        "uploader": "Creator",
        "extractor_key": "Youtube",
        "formats": [
            {
                "format_id": "137", "ext": "mp4", "vcodec": "avc1.640028",
                "acodec": "none", "height": 1080, "width": 1920,
                "tbr": 4000, "filesize": 1000,
            },
            {
                "format_id": "140", "ext": "m4a", "vcodec": "none",
                "acodec": "mp4a.40.2", "abr": 128, "filesize": 200,
            },
            {
                "format_id": "22", "ext": "mp4", "vcodec": "avc1.64001F",
                "acodec": "mp4a.40.2", "height": 720, "width": 1280,
                "tbr": 1800, "filesize": 900,
            },
            {
                "format_id": "drm", "ext": "mp4", "vcodec": "avc1",
                "acodec": "none", "height": 2160, "has_drm": True,
            },
        ],
    }


def test_format_token_round_trip_and_rejects_injected_format_ids():
    token = _format_token("137", "140")
    assert _decode_format_token(token) == ("137", "140")
    with pytest.raises(ValueError, match="unsupported_format_id"):
        _format_token("137/best", "140")
    with pytest.raises(ValueError, match="invalid_format"):
        _decode_format_token("yd1_../../etc/passwd")


def test_formats_include_real_combined_and_merged_streams(monkeypatch):
    monkeypatch.setattr("app.adapters.ytdlp._ffmpeg_binary", lambda: "/usr/bin/ffmpeg")
    formats = YtDlpAdapter._build_formats(sample_info())
    assert {item.height for item, _, _ in formats} == {1080, 720}
    full_hd = next(item for item, _, _ in formats if item.height == 1080)
    assert full_hd.container == "mp4"
    assert full_hd.has_video and full_hd.has_audio
    assert full_hd.file_size_bytes == 1200
    assert _decode_format_token(full_hd.format_id) == ("137", "140")
    assert not any(item.height == 2160 for item, _, _ in formats)


def test_formats_hide_split_streams_without_ffmpeg(monkeypatch):
    monkeypatch.setattr("app.adapters.ytdlp._ffmpeg_binary", lambda: None)
    formats = YtDlpAdapter._build_formats(sample_info())
    assert [item.height for item, _, _ in formats] == [720]


def test_formats_prefer_mp4_and_keep_mkv_as_fallback(monkeypatch):
    monkeypatch.setattr("app.adapters.ytdlp._ffmpeg_binary", lambda: "/usr/bin/ffmpeg")
    info = sample_info()
    info["formats"].extend([
        {
            "format_id": "248", "ext": "webm", "vcodec": "vp9",
            "acodec": "none", "height": 1080, "width": 1920,
            "tbr": 3500, "filesize": 900,
        },
        {
            "format_id": "251", "ext": "webm", "vcodec": "none",
            "acodec": "opus", "abr": 160, "filesize": 180,
        },
    ])
    formats = YtDlpAdapter._build_formats(info)
    assert formats[0][0].container == "mp4"
    assert any(item.height == 1080 and item.container == "mkv" for item, _, _ in formats)


def test_extractor_is_bound_to_configured_platform(monkeypatch):
    adapter = YtDlpAdapter("youtube")

    class FakeYoutubeDL:
        def __init__(self, options):
            assert options["ignoreconfig"] is True
            assert options["noplaylist"] is True
            assert options["js_runtimes"] == {"node": {}}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def extract_info(self, url, download):
            assert download is False
            return sample_info()

    fake_module = types.SimpleNamespace(YoutubeDL=FakeYoutubeDL)
    monkeypatch.setitem(sys.modules, "yt_dlp", fake_module)
    info = adapter._extract_sync("https://youtu.be/sample123")
    assert info["id"] == "sample123"

    wrong = sample_info()
    wrong["extractor_key"] = "TikTok"
    class WrongYoutubeDL(FakeYoutubeDL):
        def extract_info(self, url, download):
            return wrong
    monkeypatch.setitem(sys.modules, "yt_dlp", types.SimpleNamespace(YoutubeDL=WrongYoutubeDL))
    with pytest.raises(ValueError, match="provider_mismatch"):
        adapter._extract_sync("https://youtu.be/sample123")


def test_metadata_and_formats_share_short_lived_extraction_cache(monkeypatch):
    adapter = YtDlpAdapter("youtube")
    calls = 0

    def extract(url):
        nonlocal calls
        calls += 1
        return sample_info()

    monkeypatch.setattr(adapter, "_extract_sync", extract)
    monkeypatch.setattr("app.adapters.ytdlp._ffmpeg_binary", lambda: "/usr/bin/ffmpeg")

    async def run():
        metadata = await adapter.get_metadata("https://youtu.be/sample123")
        formats = await adapter.get_formats("https://youtu.be/sample123")
        assert metadata.title == "Authorized sample"
        assert metadata.duration_seconds == 95
        assert formats
        assert calls == 1

    asyncio.run(run())


def test_download_uses_exact_verified_selector_and_merges_without_reencoding(monkeypatch, tmp_path):
    adapter = YtDlpAdapter("youtube")
    monkeypatch.setattr(adapter, "_get_info", lambda _url: asyncio.sleep(0, result=sample_info()))
    monkeypatch.setattr("app.adapters.ytdlp._ffmpeg_binary", lambda: "/usr/bin/ffmpeg")
    target = tmp_path / "job.part"
    captured = {}

    class FakeProcess:
        returncode = None
        def __init__(self):
            self.stderr = asyncio.StreamReader()
            self.stderr.feed_data(b"AW_PROGRESS:137|45|100\nAW_PROGRESS:140|9|20\n")
            self.stderr.feed_eof()
        async def wait(self):
            output_index = captured["command"].index("--output") + 1
            template = captured["command"][output_index]
            output = Path(template.replace("%(id)s", "sample123").replace("%(ext)s", "mp4"))
            output.write_bytes(b"authorized-video-data")
            self.returncode = 0
            return 0
        async def communicate(self):
            return b"", b""
        def kill(self):
            self.returncode = -9
    async def fake_exec(*command, **kwargs):
        captured["command"] = list(command)
        return FakeProcess()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_exec)
    full_hd = next(item for item, _, _ in adapter._build_formats(sample_info()) if item.height == 1080)

    progress = []

    async def on_progress(percent):
        progress.append(percent)

    size, content_type, filename = asyncio.run(
        adapter.download_to_file(
            "https://youtu.be/sample123", full_hd.format_id, target, 1024, 30,
            progress_callback=on_progress,
        )
    )

    command = captured["command"]
    assert command[command.index("--format") + 1] == "137+140"
    assert command[command.index("--merge-output-format") + 1] == "mp4"
    assert "--ignore-config" in command
    assert "--no-playlist" in command
    assert command[command.index("--js-runtimes") + 1] == "node"
    assert "--progress" in command
    assert "--progress-template" in command
    assert progress == [37, 39]
    assert size == len(b"authorized-video-data")
    assert content_type == "video/mp4"
    assert filename == "sample123.mp4"
    assert target.read_bytes() == b"authorized-video-data"


def test_platform_registration_requires_explicit_allowlist(monkeypatch):
    from app.adapters.registry import AdapterRegistry
    import app.adapters.registry as registry_module
    from app.adapters.ytdlp import register_enabled_ytdlp_adapters

    registry = AdapterRegistry()
    monkeypatch.setattr(registry_module, "adapter_registry", registry)
    monkeypatch.delenv("AWRLOD_YTDLP_ENABLED_PLATFORMS", raising=False)
    assert register_enabled_ytdlp_adapters() == ()
    assert registry.available_platforms() == ()

    monkeypatch.setenv("AWRLOD_YTDLP_ENABLED_PLATFORMS", "tiktok,x")
    assert register_enabled_ytdlp_adapters() == ("tiktok", "x")
    assert registry.available_platforms() == ("tiktok", "x")

    monkeypatch.setenv("AWRLOD_YTDLP_ENABLED_PLATFORMS", "unknown")
    with pytest.raises(ValueError, match="Unknown yt-dlp platform IDs"):
        register_enabled_ytdlp_adapters()

    monkeypatch.setenv("AWRLOD_YTDLP_ENABLED_PLATFORMS", "youtube")
    monkeypatch.delenv("AWRLOD_YOUTUBE_WRITTEN_APPROVAL", raising=False)
    with pytest.warns(RuntimeWarning, match="YouTube yt-dlp integration remains disabled"):
        assert register_enabled_ytdlp_adapters() == ()
    assert registry.is_available("youtube") is False

    monkeypatch.setenv("AWRLOD_YOUTUBE_WRITTEN_APPROVAL", "true")
    assert register_enabled_ytdlp_adapters() == ("youtube",)
    assert registry.is_available("youtube") is True
