"""
Page Pulse — a tiny web tool that audits any URL.

How it works:
1. User submits a URL from the frontend (templates/index.html).
2. Flask receives it at POST /api/analyze.
3. We fetch the page with `requests`, parse it with BeautifulSoup,
   and pull out some basic health/SEO stats.
4. We return everything as JSON. Errors are caught and turned into
   clean, descriptive JSON error responses instead of crashes.
"""

import time
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

# How long we'll wait for a site to respond before giving up.
REQUEST_TIMEOUT_SECONDS = 8

# Pretend to be a normal browser — some sites block requests
# that don't send a User-Agent header at all.
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; PagePulseBot/1.0; "
        "+https://digitalheroesco.com)"
    )
}


def is_valid_url(url: str) -> bool:
    """Basic sanity check: does this look like a real http(s) URL?"""
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        netloc = parsed.netloc
        if not netloc or " " in netloc:
            return False
        # A real hostname has at least one dot (example.com), unless it's
        # "localhost" or a raw IP — good enough for our purposes here.
        if "." not in netloc and netloc != "localhost":
            return False
        return True
    except Exception:
        return False


def count_words(soup: BeautifulSoup) -> int:
    """Rough word count: strip scripts/styles, then split visible text."""
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator=" ")
    words = [w for w in text.split() if w.strip()]
    return len(words)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/analyze", methods=["POST"])
def analyze():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()

    # --- Validation ---------------------------------------------------
    if not url:
        return jsonify({"error": "Please provide a URL."}), 400

    # Let people type "example.com" without forcing them to add https://
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    if not is_valid_url(url):
        return jsonify({"error": f"'{url}' doesn't look like a valid URL."}), 400

    # --- Fetch ----------------------------------------------------------
    start = time.perf_counter()
    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=REQUEST_TIMEOUT_SECONDS,
            allow_redirects=True,
        )
    except requests.exceptions.Timeout:
        return jsonify({"error": "The site took too long to respond (timed out)."}), 504
    except requests.exceptions.ConnectionError:
        return jsonify({"error": "Could not connect to that URL. Check it's reachable."}), 502
    except requests.exceptions.RequestException as exc:
        return jsonify({"error": f"Request failed: {exc}"}), 502

    response_time_ms = round((time.perf_counter() - start) * 1000, 1)

    # --- Content-type check ---------------------------------------------
    content_type = response.headers.get("Content-Type", "")
    if "html" not in content_type.lower():
        return jsonify({
            "error": f"That URL didn't return an HTML page (Content-Type: {content_type or 'unknown'}).",
            "http_status": response.status_code,
            "response_time_ms": response_time_ms,
        }), 415

    # --- Parse ------------------------------------------------------------
    try:
        soup = BeautifulSoup(response.text, "html.parser")

        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else None

        meta_desc_tag = soup.find("meta", attrs={"name": "description"})
        meta_description = (
            meta_desc_tag.get("content", "").strip() if meta_desc_tag else None
        )

        h1_count = len(soup.find_all("h1"))

        images = soup.find_all("img")
        images_missing_alt = sum(
            1 for img in images if not img.get("alt", "").strip()
        )

        word_count = count_words(soup)

    except Exception as exc:
        return jsonify({"error": f"Failed to parse the page: {exc}"}), 500

    return jsonify({
        "url": url,
        "http_status": response.status_code,
        "response_time_ms": response_time_ms,
        "title": title,
        "meta_description": meta_description,
        "h1_count": h1_count,
        "image_count": len(images),
        "images_missing_alt": images_missing_alt,
        "approx_word_count": word_count,
    })


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5000)
