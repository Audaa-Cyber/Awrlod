import asyncio
import sys
import types
from pathlib import Path

import pytest

from app.adapters.ytdlp import (
    YtDlpAdapter,
    _decode_format_token,
    _format_token,
    _is_image_gallery_url,
    _gallery_format,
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


def test_tiktok_photo_audio_is_downloaded_and_muxed_into_slideshow(monkeypatch, tmp_path):
    adapter = YtDlpAdapter("tiktok")
    commands = []
    audio_info = {
        "duration": 12,
        "formats": [{
            "format_id": "audio", "vcodec": "none", "acodec": "mp4a.40.2",
        }],
    }
    async def get_info(url):
        assert "/video/123456" in url
        return audio_info
    monkeypatch.setattr(adapter, "_get_info", get_info)
    monkeypatch.setattr("app.adapters.ytdlp._ffmpeg_binary", lambda: "ffmpeg")

    class FakeProcess:
        returncode = None
        def __init__(self, command):
            self.command = command
        async def wait(self):
            command = self.command
            if "gallery_dl" in command:
                destination = Path(command[command.index("--destination") + 1])
                (destination / "001.jpg").write_bytes(b"first-image")
                (destination / "002.jpg").write_bytes(b"second-image")
            elif "yt_dlp" in command:
                output = command[command.index("--output") + 1]
                Path(output.replace("%(ext)s", "m4a")).write_bytes(b"soundtrack")
            else:
                Path(command[-1]).write_bytes(b"video-with-audio")
            self.returncode = 0
            return 0
        async def communicate(self):
            return b"", b""
        def kill(self):
            self.returncode = -9

    async def fake_exec(*command, **kwargs):
        commands.append(list(command))
        return FakeProcess(list(command))

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_exec)
    target = tmp_path / "slideshow.part"
    size, content_type, filename = asyncio.run(
        adapter.download_to_file(
            "https://www.tiktok.com/@creator/photo/123456",
            _gallery_format("tiktok").format_id,
            target, 1024 * 1024, 30,
        )
    )
    assert size == len(b"video-with-audio")
    assert content_type == "video/mp4"
    assert filename == "123456.mp4"
    audio_command = next(command for command in commands if "yt_dlp" in command)
    assert audio_command[audio_command.index("--format") + 1] == "bestaudio"
    assert "https://www.tiktok.com/@creator/video/123456" in audio_command
    ffmpeg_command = next(command for command in commands if command[0] == "ffmpeg")
    assert "-map" in ffmpeg_command
    assert "1:a:0" in ffmpeg_command
    assert "-shortest" in ffmpeg_command
    assert ffmpeg_command[ffmpeg_command.index("-threads") + 1] == "1"
    assert ffmpeg_command[ffmpeg_command.index("-preset") + 1] == "ultrafast"
    assert ffmpeg_command[-3:-1] == ["-f", "mp4"]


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



def test_gallery_routing_only_uses_unambiguous_photo_urls():
    assert _is_image_gallery_url("tiktok", "https://www.tiktok.com/@creator/photo/123456")
    assert _is_image_gallery_url("facebook", "https://www.facebook.com/user/photo.php?fbid=123456")
    assert not _is_image_gallery_url("instagram", "https://www.instagram.com/p/ABC123/")
    assert not _is_image_gallery_url("x", "https://x.com/user/status/123456")
    assert not _is_image_gallery_url("facebook", "https://www.facebook.com/user/posts/123456")
    assert not _is_image_gallery_url("tiktok", "https://www.tiktok.com/@creator/video/123456")
    assert not _is_image_gallery_url("youtube", "https://youtu.be/123456")


def test_photo_post_exposes_one_mp4_format_and_metadata():
    adapter = YtDlpAdapter("tiktok")
    url = "https://www.tiktok.com/@creator/photo/123456"
    metadata = asyncio.run(adapter.get_metadata(url))
    formats = asyncio.run(adapter.get_formats(url))
    assert metadata.source_id == "123456"
    assert metadata.creator_name == "creator"
    assert formats == [_gallery_format("tiktok")]
    assert formats[0].container == "mp4"
    assert formats[0].has_video
    assert formats[0].has_audio


def test_gallery_download_renders_images_as_mp4_when_no_sound(monkeypatch, tmp_path):
    adapter = YtDlpAdapter("tiktok")
    commands = []
    monkeypatch.setattr(adapter, "_get_info", lambda _url: asyncio.sleep(0, result={"formats": []}))
    monkeypatch.setattr("app.adapters.ytdlp._ffmpeg_binary", lambda: "ffmpeg")

    class FakeProcess:
        returncode = None
        def __init__(self, command):
            self.command = command
        async def wait(self):
            if "-m" in self.command and "gallery_dl" in self.command:
                destination = Path(self.command[self.command.index("--destination") + 1])
                (destination / "001.jpg").write_bytes(b"first-image")
                (destination / "002.webp").write_bytes(b"second-image")
            else:
                Path(self.command[-1]).write_bytes(b"rendered-mp4")
            self.returncode = 0
            return 0
        async def communicate(self):
            return b"", b""
        def kill(self):
            self.returncode = -9

    async def fake_exec(*command, **kwargs):
        commands.append(list(command))
        if command[0] == "ffmpeg":
            concat_path = Path(command[command.index("-i") + 1])
            commands.append(["concat-content", concat_path.read_text()])
        return FakeProcess(list(command))

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_exec)
    target = tmp_path / "gallery.part"
    size, content_type, filename = asyncio.run(
        adapter.download_to_file(
            "https://www.tiktok.com/@creator/photo/123456",
            _gallery_format("tiktok").format_id,
            target,
            1024 * 1024,
            30,
        )
    )
    assert size == len(b"rendered-mp4")
    assert content_type == "video/mp4"
    assert filename == "123456.mp4"
    assert target.read_bytes() == b"rendered-mp4"
    assert any("gallery_dl" in command for command in commands)
    ffmpeg_command = next(command for command in commands if command[0] == "ffmpeg")
    assert "-an" in ffmpeg_command
    assert ffmpeg_command[-3:-1] == ["-f", "mp4"]
    concat_content = next(command[1] for command in commands if command[0] == "concat-content")
    assert "duration 3.0000" in concat_content



def test_facebook_photo_post_soundtrack_is_muxed_when_exposed(monkeypatch, tmp_path):
    adapter = YtDlpAdapter("facebook")
    url = "https://www.facebook.com/user/photo.php?fbid=123456"
    commands = []

    async def get_info(candidate):
        assert candidate == url
        return {
            "duration": 8,
            "formats": [{
                "format_id": "audio", "vcodec": "none",
                "acodec": "mp4a.40.2",
            }],
        }

    monkeypatch.setattr(adapter, "_get_info", get_info)
    monkeypatch.setattr("app.adapters.ytdlp._ffmpeg_binary", lambda: "ffmpeg")

    class FakeProcess:
        returncode = None
        def __init__(self, command):
            self.command = command
        async def wait(self):
            command = self.command
            if "gallery_dl" in command:
                destination = Path(command[command.index("--destination") + 1])
                (destination / "001.jpg").write_bytes(b"photo")
            elif "yt_dlp" in command:
                output = command[command.index("--output") + 1]
                Path(output.replace("%(ext)s", "m4a")).write_bytes(b"soundtrack")
            else:
                Path(command[-1]).write_bytes(b"merged-mp4")
            self.returncode = 0
            return 0
        async def communicate(self):
            return b"", b""
        def kill(self):
            self.returncode = -9

    async def fake_exec(*command, **kwargs):
        commands.append(list(command))
        return FakeProcess(list(command))

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_exec)
    target = tmp_path / "facebook-gallery.part"
    size, content_type, filename = asyncio.run(
        adapter.download_to_file(
            url, _gallery_format("facebook").format_id,
            target, 1024 * 1024, 30,
        )
    )
    assert size == len(b"merged-mp4")
    assert content_type == "video/mp4"
    assert filename == "123456.mp4"
    audio_command = next(command for command in commands if "yt_dlp" in command)
    assert audio_command[audio_command.index("--format") + 1] == "bestaudio"
    assert audio_command[-1] == url
    ffmpeg_command = next(command for command in commands if command[0] == "ffmpeg")
    assert "1:a:0" in ffmpeg_command
    assert ffmpeg_command[-3:-1] == ["-f", "mp4"]
