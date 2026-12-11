from fastapi.testclient import TestClient

from api import create_app
from test_transform import LEGACY
from transform import transform_record


def make_client(tmp_path):
    return TestClient(create_app(str(tmp_path / "api_test.db")))


def test_post_then_get_customer(tmp_path):
    client = make_client(tmp_path)
    record = transform_record(LEGACY)

    response = client.post("/customers", json=record)
    assert response.status_code == 201

    fetched = client.get("/customers/C001")
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Blue Media"
    assert fetched.json()["max_channels"] == 12


def test_post_is_idempotent(tmp_path):
    client = make_client(tmp_path)
    record = transform_record(LEGACY)
    assert client.post("/customers", json=record).status_code == 201
    assert client.post("/customers", json=record).status_code == 201


def test_post_rejects_incomplete_record(tmp_path):
    client = make_client(tmp_path)
    response = client.post("/customers", json={"customer_id": "C002"})
    assert response.status_code == 422


def test_unknown_customer_returns_404(tmp_path):
    client = make_client(tmp_path)
    assert client.get("/customers/NOPE").status_code == 404
