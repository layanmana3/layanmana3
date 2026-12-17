import json
import pytest
from fastapi.testclient import TestClient
import app

client = TestClient(app.app)


@pytest.fixture
def spec(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_FILE", str(tmp_path / "test.db"))
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    return json.loads((app.assets / "sample.json").read_text())


def test_run_and_replay(spec):
    assert client.get("/").status_code == 200
    assert client.get("/history").json() == []
    assert "No failing" in client.post("/explain").json()["note"]
    result = client.post("/run", json=spec).json()
    assert [x["value"] for x in result["cases"]] == [0, 1, 50, 51]
    assert [x["status"] for x in result["cases"]] == ["pass"] * 3 + ["fail"]
    assert client.get("/history").json() == [result]
    assert "51" in client.post("/explain").json()["note"]


def test_plan_only(spec):
    spec["paths"]["/orders"] = spec["paths"].pop("/books")
    cases = client.post("/run", json=spec).json()["cases"]
    assert all(c["status"] == "planned" for c in cases)


@pytest.mark.parametrize("payload", [{}, {"openapi":"3.0","paths":{}}, {"openapi":"3.0","paths":[]}])
def test_invalid(payload):
    assert client.post("/run", json=payload).status_code == 422


def test_model_stub(spec, monkeypatch):
    client.post("/run", json=spec)
    monkeypatch.setenv("OPENAI_API_KEY", "stub")
    monkeypatch.setattr(app.httpx, "post", lambda *a, **kw: app.httpx.Response(
        200, request=app.httpx.Request("POST", "https://example.org"),
        json={"choices":[{"message":{"content":"Check upper bound"}}]}))
    assert client.post("/explain").json()["note"] == "Check upper bound"
