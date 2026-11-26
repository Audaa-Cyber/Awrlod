from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_platform_list_keeps_all_targets_visible():
    response = client.get("/api/v1/platforms")
    assert response.status_code == 200
    platforms = response.json()["platforms"]
    assert {item["id"] for item in platforms} == {
        "youtube", "tiktok", "instagram", "facebook", "x"
    }
    assert all(item["integration_status"] == "unavailable" for item in platforms)


def test_inspect_recognizes_youtube_without_fetching():
    response = client.post(
        "/api/v1/inspect",
        json={"url": "https://youtu.be/dQw4w9WgXcQ"},
    )
    assert response.status_code == 200
    assert response.json()["platform"] == "youtube"
    assert response.json()["integration_status"] == "unavailable"


def test_inspect_rejects_http():
    response = client.post(
        "/api/v1/inspect",
        json={"url": "http://youtube.com/watch?v=example"},
    )
    assert response.status_code == 422


def test_inspect_rejects_spoofed_domain():
    response = client.post(
        "/api/v1/inspect",
        json={"url": "https://youtube.com.attacker.example/video"},
    )
    assert response.status_code == 422


def test_inspect_rejects_ip_literal():
    response = client.post(
        "/api/v1/inspect",
        json={"url": "https://127.0.0.1/video"},
    )
    assert response.status_code == 422


def test_inspect_rejects_credentials():
    response = client.post(
        "/api/v1/inspect",
        json={"url": "https://user:pass@youtube.com/watch?v=example"},
    )
    assert response.status_code == 422


def test_inspect_rejects_unknown_fields():
    response = client.post(
        "/api/v1/inspect",
        json={"url": "https://youtube.com/watch?v=example", "extra": "no"},
    )
    assert response.status_code == 422
