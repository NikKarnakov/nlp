import pytest

ID = "d0000000-0000-0000-0000-000000000001"
URL = f"/api/v1/rhymes/{ID}/accuracy"
CALC = "/api/v1/rhymes/accuracy"
QUEUE = "/api/v1/moderation/priorities"
AUTH = {"Authorization": "Bearer test-token"}


@pytest.mark.parametrize(
    "value,score,known",
    [
        (0.95, 0.95, True),
        (None, 0, False),
        (0, 0, True),
        (-1, 0, True),
        (2, 1, True),
        (float("nan"), 0, False),
    ],
)
def test_accuracy(client, value, score, known):
    client.db.execute("UPDATE pg_temp.rhyme_matches SET accuracy_score=%s", (value,))
    assert client.get(URL).json() == {
        "rhyme_match_id": ID,
        "word_1": "морозы",
        "word_2": "слёзы",
        "accuracy_score": score,
        "accuracy_percent": score * 100,
        "has_score": known,
    }


def test_errors(client):
    assert client.get(URL.replace(ID, "bad")).status_code == 422
    assert client.get(URL.replace(ID, "0" * 32)).status_code == 404


@pytest.mark.parametrize(
    "right,percent",
    [
        (["о", "з", "ы"], 100),
        (["о", "с", "ы"], 66.67),
        (["о", "з"], 66.67),
        (["а", "м", "у"], 0),
        (["о", "з", "ы", "м"], 75),
    ],
)
def test_endings(client, right, percent):
    left = ["о", "з", "ы"]
    for a, b in [(left, right), (right, left)]:
        assert (
            client.post(CALC, json={"left": a, "right": b}).json()["accuracy_percent"]
            == percent
        )
    assert client.get(URL).json()["accuracy_score"] == 0.95


@pytest.mark.parametrize("bad", [[], [" "], ["а"] * 129])
def test_invalid(client, bad):
    assert client.post(CALC, json={"left": bad, "right": ["а"]}).status_code == 422


def test_access(client, monkeypatch):
    assert client.get(QUEUE).status_code == 401
    assert (
        client.get(QUEUE, headers={"Authorization": "Bearer wrong"}).status_code == 403
    )
    monkeypatch.delenv("MODERATOR_TOKEN")
    assert client.get(QUEUE, headers=AUTH).status_code == 503


def test_priorities(client):
    data = client.get(QUEUE, headers=AUTH).json()
    assert data["total"] == 4
    assert [
        (r["task_type"], r["priority"], r["pending_count"], r["in_progress_count"])
        for r in data["items"]
    ] == [
        ("rhyme", 5, 0, 1),
        ("poem", 2, 0, 0),
        ("word", 2, 2, 1),
        ("other", None, 0, 0),
    ]
    client.db.execute(
        "UPDATE pg_temp.moderation_config SET priority=9 WHERE task_type='word'"
    )
    assert client.get(QUEUE, headers=AUTH).json()["items"][0]["task_type"] == "word"


def test_pages(client):
    page = client.get(QUEUE + "?only_active=true&limit=1&offset=1", headers=AUTH).json()
    assert page["total"] == 2 and len(page["items"]) == 1
    assert page["items"][0]["task_type"] == "word"
    assert client.get(QUEUE + "?offset=10", headers=AUTH).json() == {
        "total": 4,
        "items": [],
    }
    assert client.get(QUEUE + "?limit=0", headers=AUTH).status_code == 422
    client.db.execute("DELETE FROM pg_temp.moderation_config")
    assert client.get(QUEUE, headers=AUTH).json() == {"total": 0, "items": []}


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE pg_temp.users SET banned_to=now()+interval '1 hour'",
        "UPDATE pg_temp.roles SET name='reader'",
        "DELETE FROM pg_temp.users",
    ],
)
def test_access_change(client, change):
    assert client.get(QUEUE, headers=AUTH).status_code == 200
    client.db.execute(change)
    assert client.get(QUEUE, headers=AUTH).status_code == 403


def test_expired_ban(client):
    client.db.execute("UPDATE pg_temp.users SET banned_to=now()-interval '1 hour'")
    assert client.get(QUEUE, headers=AUTH).status_code == 200


def test_config_invalid(client, monkeypatch):
    monkeypatch.delenv("MODERATOR_USER_ID")
    assert client.get(QUEUE, headers=AUTH).status_code == 503


def test_ui(client):
    assert client.get("/health").json() == {"database": "ok"}
    assert "Созвучие" in client.get("/").text
    assert client.get("/assets/app.js").status_code == 200
    assert client.get("/openapi.json").status_code == 200
