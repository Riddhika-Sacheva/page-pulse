# Page Pulse

A small web tool that audits any URL — HTTP status, response time,
title, meta description, H1 count, images missing alt text, and an
approximate word count.

## Setup

```bash
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000 in your browser. (If port 5000 is already
in use, e.g. by macOS AirPlay, change the port number at the bottom
of `app.py`.)

## Running the tests

```bash
pytest
```

Tests live in `tests/test_app.py` and use Flask's test client with
`requests.get` mocked out — so they run instantly and don't depend on
the internet or any real website staying online. They cover:

- **Happy path** — a well-formed HTML page returns a complete, correct report.
- **Failure cases** — missing URL, malformed URL, request timeout,
  connection failure, and a non-HTML response (e.g. a PDF).

## API contract

### `POST /api/analyze`

**Request body:**
```json
{ "url": "https://example.com" }
```
`url` may omit the `https://` prefix — it's added automatically.

**Success response — `200 OK`:**
```json
{
  "url": "https://example.com",
  "http_status": 200,
  "response_time_ms": 364.1,
  "title": "Example Domain",
  "meta_description": "...",
  "h1_count": 1,
  "image_count": 3,
  "images_missing_alt": 1,
  "approx_word_count": 220
}
```

**Error responses** — always a JSON body shaped as `{"error": "..."}`,
with an HTTP status that reflects what went wrong:

| Status | Meaning |
|---|---|
| `400` | Missing or malformed URL |
| `415` | The URL didn't return an HTML page (e.g. a PDF or image) |
| `502` | Couldn't connect to the target site |
| `504` | The target site took too long to respond |
| `500` | Unexpected parsing failure |

The frontend never gets a raw crash — every failure path returns one
of these structured errors.

## Design decisions

**1. Mocking the network in tests instead of hitting real websites.**
Tests call `/api/analyze` through Flask's test client with
`requests.get` replaced by a fake response. Testing against a real
website would make the test suite slow, flaky (the site could change
or go down), and dependent on an internet connection. Mocking keeps
tests fast, deterministic, and focused on *our* code's behavior, not
a third party's.

**2. Auto-prepending `https://` when the user omits it.**
Typing "github.com" instead of "https://github.com" is a natural
thing to do, and rejecting it outright would be a frustrating,
unnecessary failure. The tradeoff is that the validation step has to
work a little harder afterward to make sure the *result* is still a
real, well-formed URL — so this isn't just a convenience shortcut, it
comes with an obligation to validate more carefully.

**3. Treating "not HTML" as a client error (415), not a server error.**
When the target URL returns a PDF, image, or other non-HTML content,
the app returns HTTP 415 ("Unsupported Media Type") rather than a
generic 500. This is more honest API design: the server didn't fail
— the *request* was for something the endpoint isn't built to
analyze. Distinct status codes let a frontend (or another developer)
handle different failure modes differently, instead of treating every
error the same way.

## Deploy for free (Render)

1. Push this folder to a public GitHub repo.
2. Go to https://render.com → New → Web Service → connect your repo.
3. Settings:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
4. Deploy. Render gives you a live `https://your-app.onrender.com` URL.

## Deliverables checklist

- [x] Public GitHub repo
- [x] Live deployed link
- [x] Footer credit line
- [x] Tests (`tests/test_app.py`) — happy path + 4 failure cases
- [x] README covering setup, API contract, and design decisions
- [ ] Loom demo walkthrough
