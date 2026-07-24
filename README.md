# Page Pulse

A small web tool that audits any URL — HTTP status, response time,
title, meta description, H1 count, images missing alt text, and an
approximate word count.

## Run it locally

```bash
pip install -r requirements.txt
python app.py
```

Then open http://localhost:5000 in your browser.

## How it's built

- **Backend:** Flask. One endpoint, `POST /api/analyze`, which takes
  `{"url": "..."}`, fetches the page with `requests`, parses it with
  `BeautifulSoup`, and returns a JSON report.
- **Frontend:** a single HTML page (`templates/index.html`) with plain
  JavaScript — no framework needed for something this small.
- **Error handling:** invalid URLs, connection failures, timeouts, and
  non-HTML responses all return clean JSON errors with sensible HTTP
  status codes (400/415/502/504) instead of crashing the server.

## Deploy for free (Render)

1. Push this folder to a public GitHub repo.
2. Go to https://render.com → New → Web Service → connect your repo.
3. Settings:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
4. Deploy. Render gives you a live `https://your-app.onrender.com` URL.

(Railway or PythonAnywhere work the same way if you prefer those.)

## Deliverables checklist

- [ ] Push to a **public** GitHub repo
- [ ] Deploy and get a **live URL**
- [ ] Footer credit line is already included in `index.html`
- [ ] Submit both the repo link and the live URL
