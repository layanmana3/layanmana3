# TestPilot

An OpenAPI 3 boundary test planner with a local simulator. Try the sample and find the upper-bound bug. The API contract allows 50 books, but the fixture also accepts 51.

![Example dashboard showing a failed upper bound check](demo.png)
## Run locally

With Python 3.12 and Node 24, use an isolated Python environment and run these commands here.

```sh
python -m pip install -r requirements.txt
npm install
npx esbuild dashboard.jsx --bundle --minify --outfile=public/app.js
python -m pytest --cov=app
python -m uvicorn app:app
```

Open http://127.0.0.1:8000 and select **Run sample**. Expect three passes and one deliberate failure. Explain the mismatch, export the JSON report or revisit the last 20 runs. SQLite stores all local runs until you remove runs.sqlite.

For PostgreSQL, set DB_PASSWORD to a new URL-safe local password and run `docker compose up --build`. Keep the service local. There is no user authentication.

## Architecture

```mermaid
flowchart TD
 UI[React dashboard] --> API[FastAPI]
 API --> Plan[Boundary generator]
 Plan --> Fixture[Local books fixture]
 Plan --> Cases[Unexecuted plans]
 Fixture --> Store[(SQLite or PostgreSQL)]
 Cases --> Store
 Store --> Explain[Local diagnosis or optional model]
```

## API

- POST /run accepts JSON like [the example](public/sample.json). GET operations need an explicit 200 response and integer query parameters with inclusive minimum and maximum. Each parameter produces four isolated cases. The planner assumes HTTP 422 outside the bounds and ignores references, authentication, and combinations of parameters.
- Only GET /books with limit is simulated. Other requests stay marked planned. No uploaded server URL is contacted.
- GET /history returns the latest 20 reports. POST /explain uses the latest run. See /docs for interactive documentation.
- For optional model explanations set OPENAI_API_KEY in the local server environment. MODEL defaults to gpt-4.1-mini. Clicking Explain sends fixed labels and numeric outcomes to OpenAI and may incur charges. The default offline explanation targets the bundled example.

The Python tests exercise the fixture, invalid inputs, history and a mocked model response. Coverage measures app.py only.
