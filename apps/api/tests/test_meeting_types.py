from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.system_prompts import get_meeting_type_registry


def _build_client(monkeypatch, tmp_path):
    monkeypatch.setenv('DATA_DIR', str(tmp_path))
    monkeypatch.setenv('R2_ENABLED', 'false')
    get_settings.cache_clear()
    get_meeting_type_registry.cache_clear()
    return TestClient(app)


def test_meeting_type_config_endpoint(monkeypatch, tmp_path):
    client = _build_client(monkeypatch, tmp_path)
    resp = client.get('/config/meeting-types')
    assert resp.status_code == 200
    body = resp.json()

    assert body['default_type'] == 'general'
    ids = {item['id'] for item in body['items']}
    assert {'general', 'project_sync', 'retrospective', 'interview'}.issubset(ids)


def test_create_meeting_with_valid_type(monkeypatch, tmp_path):
    client = _build_client(monkeypatch, tmp_path)
    resp = client.post(
        '/meetings',
        json={
            'title': 'Weekly project sync',
            'meeting_type': 'project_sync',
            'participants': ['Alice', 'Bob'],
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body['meeting_type'] == 'project_sync'


def test_create_meeting_with_invalid_type_falls_back(monkeypatch, tmp_path):
    client = _build_client(monkeypatch, tmp_path)
    resp = client.post(
        '/meetings',
        json={
            'title': 'Unknown type meeting',
            'meeting_type': 'not_a_real_type',
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body['meeting_type'] == 'general'
