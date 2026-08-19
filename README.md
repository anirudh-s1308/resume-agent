# Resume Screening Agent

An async FastAPI service that screens a batch of resumes against a job description using
Gemini 2.5 Flash, scores each candidate on a 100-point rubric, and persists the results to
SQLite + a downloadable CSV.

```
FastAPI (app/main.py)
  -> Document Parser (app/services/parser.py)         [pypdf / python-docx / plain text]
  -> Gemini 2.5 Flash Screener (app/services/screener.py)  [structured Pydantic output]
  -> Dual Persistence (app/utils/storage.py)           [SQLite via SQLModel + CSV export]
```

---

## 1. Requirements

- **Python 3.14+** (pinned in `.python-version` / `pyproject.toml`). You do not need this
  installed system-wide — `uv` will download an isolated 3.14 interpreter for you.
- **[uv](https://docs.astral.sh/uv/)** for dependency management (`pip install uv` or see
  the uv docs for a native installer).
- **A Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey). The free
  tier is sufficient for testing.

## 2. Setup

```bash
# 1. Install dependencies (also downloads Python 3.14 automatically if missing)
uv sync

# 2. Create your local env file
cp .env.example .env
```

Edit `.env` and set your key:

```
GEMINI_API_KEY=your_real_key_here
GEMINI_MODEL_ID=gemini-2.5-flash
APP_HOST=0.0.0.0
APP_PORT=8000
```

> **This step is not optional.** `app/config.py` builds a `Settings()` object at import
> time, so if `GEMINI_API_KEY` is missing the app fails immediately on startup with a
> `pydantic.ValidationError`, before uvicorn even binds a port.

## 3. Run

```bash
uv run uvicorn app.main:app --reload --port 8000
```

Then open `http://127.0.0.1:8000/docs` for interactive Swagger docs, or hit:

```bash
curl http://127.0.0.1:8000/health
```

### Try it with the bundled sample data

```bash
curl -X POST http://127.0.0.1:8000/api/v1/screen \
  -F "job_description=@data/job_descriptions/senior_backend_dev.txt" \
  -F "resumes=@data/sample_resumes/01_Alice_Smith_Senior_Backend.txt" \
  -F "resumes=@data/sample_resumes/02_Bob_Jones_Junior_Dev.txt"
```

This returns a ranked JSON list and also writes a CSV to `output/` and a row to
`screening_history.db`.

## 4. Run the tests

```bash
uv run pytest -q
```

All 15 tests pass out of the box and mock the Gemini client, so **no API key is required
to run the test suite**.

---

## Architectural decisions

- **`google-genai` structured output mode**: `screener.py` passes the `CandidateEvaluation`
  Pydantic model directly as `response_schema` with `response_mime_type="application/json"`,
  so Gemini is constrained to return JSON that maps 1:1 onto the app's schema instead of
  free text that would need to be parsed/regex'd.
- **Async fan-out with a semaphore**: all resumes in a batch are screened concurrently via
  `asyncio.gather`, throttled to 5 concurrent Gemini calls (`asyncio.Semaphore(5)`) so a
  50-resume batch doesn't blow past API rate limits or open too many sockets at once.
- **Per-file error isolation**: each resume is wrapped in its own try/except inside
  `process_file`. A single corrupt PDF or a Gemini failure for one candidate returns a
  graceful "Parse Error" / score-0 / Reject record instead of failing the whole batch
  (verified in `tests/test_api.py::test_screen_resumes_with_unparseable_file`).
  This was the single most important reliability decision in the codebase — worth calling
  out on a resume/portfolio README.
- **Dual persistence, not just a database**: every batch is written to both SQLite
  (queryable history via `/api/v1/history`) and a timestamped CSV in `output/`
  (`shortlist_<role>_<timestamp>.csv`) so a non-technical hiring manager can open the
  result in Excel without needing DB access.
- **Blocking I/O pushed off the event loop**: the CSV write + SQLite commit
  (`persist_screening_run`) is synchronous code, so it's run via `asyncio.to_thread(...)`
  from the async route handler instead of blocking the FastAPI event loop.
- **Context-window safety**: resume text is truncated to 15,000 characters before being
  sent to Gemini, to keep prompt size (and cost) bounded regardless of how large an
  uploaded resume is.
- **SQLModel for the ORM layer**: gives Pydantic-style validation and a SQLAlchemy engine
  in one model definition, and pairs naturally with FastAPI's dependency-injected sessions
  (`Depends(get_session)`).

---

## Known limitations

- **No retry/backoff on Gemini calls.** A transient 429/500 from the API is currently
  treated the same as a permanent failure — the candidate is scored 0 and marked
  "Parse Error" rather than retried. Fine for a demo/portfolio project; a production
  version should add exponential backoff (e.g. via `tenacity`, which is already a
  transitive dependency).
- **No score-consistency check.** The four rubric sub-scores (skills/experience/impact/
  education) and `overall_score` are all generated independently by the model in one
  response — there's no post-hoc validation that they actually sum to `overall_score`.
  In practice Gemini is fairly consistent at temperature 0.1, but this isn't enforced in
  code.
- **DOCX table content is dropped.** `parser.py` only reads `doc.paragraphs`, not tables.
  Resumes that use a table-based/columnar layout (common in some templates) will silently
  lose that content — no error is raised, the candidate is just evaluated on less
  information.
- **Scanned/image-only PDFs return no text** (`pypdf` does no OCR), which is caught and
  surfaces as a graceful "Parse Error," but the candidate is effectively auto-rejected
  with no signal to the user about *why* other than the error string.
- **No auth, no rate limiting on the API itself, no CORS config.** This is an internal/demo
  service as shipped — do not expose `/api/v1/screen` to the public internet without adding
  an auth layer, since anyone with access can burn your Gemini quota.
- **SQLite is single-file and not designed for concurrent writers.** Fine for local/single
  instance use; would need Postgres for multi-instance deployment.
- **No frontend/UI.** This is an API-only service (Swagger UI at `/docs` is the only
  built-in way to interact with it without `curl`/Postman).
- **Non-determinism.** `temperature=0.1` (not `0`), so re-running the same JD/resume pair
  can occasionally shift scores by a point or two.

---

## Is this fresher-worthy?

Yes, and slightly above the median "fresher project" bar. What stands out:
async fan-out with a bounded semaphore, per-item error isolation instead of a batch-wide
try/except, offloading blocking I/O with `asyncio.to_thread`, structured LLM output via
Pydantic schemas instead of prompt-and-pray JSON parsing, and a real test suite (15 tests)
that mocks the LLM client so CI doesn't need a live API key. The gaps (no retries, no score
validation, no auth) are exactly the kind of thing an interviewer would expect a fresher
*not* to have handled yet, and they're good, concrete talking points if asked "what would
you do differently in production."

## Can someone else run this in one shot?

Not quite as shipped — the two blockers were an **empty README** (fixed by this file) and
the **missing `.env`** (expected, since it's gitignored — see Setup above). With both of
those addressed, `uv sync && cp .env.example .env` (+ adding a real key) `&& uv run
uvicorn app.main:app --reload` gets a fresh clone running end to end; this was verified in
a clean environment while writing this README. The bundled `data/sample_resumes/` and
`data/job_descriptions/` files exist specifically so a reviewer can test immediately without
hunting for real resumes.

One piece of repo hygiene worth doing before sharing this further: `screening_history.db`,
`output/*.csv`, and the various `__pycache__`/`.coverage` files are currently sitting in the
project despite being listed in `.gitignore` — they were likely added before the gitignore
rules existed. Delete them and they won't come back on future runs.
