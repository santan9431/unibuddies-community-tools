import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database import database_path, uploads_dir

@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("UB_DATABASE_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("UB_UPLOADS_DIR", str(tmp_path / "uploads"))
    with TestClient(app) as test_client:
        yield test_client

def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_create_and_search_link_resource(client):
    created = client.post("/api/resources", json={
        "title": "Economics notes", "subject": "Economics",
        "institution": "Example University", "original_url": "https://example.com/notes"
    })
    assert created.status_code == 201
    result = client.get("/api/resources", params={"subject": "Economics"})
    assert result.status_code == 200
    assert result.json()["items"][0]["title"] == "Economics notes"

def test_upload_and_download(client):
    response = client.post("/api/resources/upload",
        data={"title": "Sample notes", "subject": "Accounting"},
        files={"file": ("sample.txt", b"hello student", "text/plain")})
    assert response.status_code == 201
    resource_id = response.json()["id"]
    download = client.get(f"/api/resources/{resource_id}/download")
    assert download.status_code == 200
    assert download.content == b"hello student"

def test_reject_unsupported_extension(client):
    response = client.post("/api/resources/upload",
        data={"title": "Executable"},
        files={"file": ("bad.exe", b"no", "application/octet-stream")})
    assert response.status_code == 415
