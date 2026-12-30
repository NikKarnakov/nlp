from fastapi.testclient import TestClient
from psycopg import OperationalError

from app import db
from app.main import app


def test_read_only_pool():
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        with db.get_pool().connection() as conn:
            assert conn.execute("SHOW transaction_read_only").fetchone()[0] == "on"
    assert db._pool is None


def test_unconfigured(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 503


def test_database_failure(monkeypatch):
    def offline():
        raise OperationalError("private connection string")

    monkeypatch.setattr(db, "get_pool", offline)
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 503
        assert "private" not in response.text
