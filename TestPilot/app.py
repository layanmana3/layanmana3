"""Local OpenAPI response checks. Uploaded documents never select a network host."""
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="TestPilot")
assets = Path(__file__).parent / "public"
app.mount("/ui", StaticFiles(directory=assets), name="ui")


def database(write=None):
    url = os.getenv("DATABASE_URL")
    if url:
        import psycopg
        db = psycopg.connect(url)
    else:
        db = sqlite3.connect(os.getenv("DB_FILE", "runs.sqlite"))
    try:
        with db:
            cur = db.cursor()
            cur.execute("CREATE TABLE IF NOT EXISTS runs (stamp TEXT PRIMARY KEY, report TEXT)")
            if write:
                values = "%s,%s" if url else "?,?"
                cur.execute(f"INSERT INTO runs VALUES ({values})", (write["at"], json.dumps(write)))
            cur.execute("SELECT report FROM runs ORDER BY stamp DESC LIMIT 20")
            return [json.loads(r[0]) for r in cur.fetchall()]
    finally:
        db.close()


def generate(spec):
    if not str(spec.get("openapi", "")).startswith("3."):
        raise ValueError("Choose an OpenAPI 3 JSON document.")
    cases = []
    for path, item in spec["paths"].items():
        operation = item.get("get", {})
        if "200" not in operation.get("responses", {}):
            continue
        params = item.get("parameters", []) + operation.get("parameters", [])
        for param in params:
            schema = param.get("schema", {})
            if param.get("in") != "query" or schema.get("type") != "integer":
                continue
            low, high = schema.get("minimum"), schema.get("maximum")
            if type(low) != int or type(high) != int or low >= high:
                continue
            if len(cases) >= 100:
                raise ValueError("Limit the document to 25 bounded query parameters.")
            for label, value, expected in [
                ("Below minimum", low - 1, 422), ("Minimum", low, 200),
                ("Maximum", high, 200), ("Above maximum", high + 1, 422)
            ]:
                cases.append(dict(path=path, name=param["name"], value=value,
                                  label=label, expected=expected))
    if not cases:
        raise ValueError("Need GET with a 200 response and a bounded integer query parameter.")
    return cases


@app.get("/")
def home():
    return FileResponse(assets / "index.html")


@app.get("/history")
def history():
    return database()


@app.post("/run")
def run(spec: dict):
    try:
        cases = generate(spec)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise HTTPException(422, str(exc)) from exc
    for case in cases:
        # The fixture intentionally accepts 51, exposing an off-by-one error.
        if case["path"] == "/books" and case["name"] == "limit":
            case["actual"] = 200 if 1 <= case["value"] <= 51 else 422
        else:
            case["actual"] = None
        case["status"] = ("planned" if case["actual"] is None else
                          "pass" if case["actual"] == case["expected"] else "fail")
    report = {"at": datetime.now(timezone.utc).isoformat(), "cases": cases}
    database(report)
    return report


@app.post("/explain")
def explain():
    reports = database()
    failures = [c for c in reports[0]["cases"] if c["status"] == "fail"] if reports else []
    if not failures:
        return {"note": "No failing cases in the latest run."}
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        return {"note": "Local diagnosis · Compare the inclusive bounds in the spec with the fixture. The sample accepts 51 even though its maximum is 50."}
    # Only fixed labels and numeric results leave the process.
    stats = [{k: f[k] for k in ("label", "value", "expected", "actual")} for f in failures]
    try:
        response = httpx.post("https://api.openai.com/v1/chat/completions",
            headers={"Authorization": "Bearer " + key}, timeout=20,
            json={"model": os.getenv("MODEL", "gpt-4.1-mini"), "messages": [
                {"role": "user", "content": "Explain these API boundary failures and suggest a regression test in 60 words. " + json.dumps(stats)}]})
        response.raise_for_status()
        return {"note": response.json()["choices"][0]["message"]["content"]}
    except (httpx.HTTPError, ValueError, IndexError, TypeError, KeyError) as exc:
        raise HTTPException(502, "Model unavailable. Check server configuration.") from exc
