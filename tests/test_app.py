"""
Tests for Page Pulse's /api/analyze endpoint.

We use Flask's test client (no real server needs to be running) and
mock out `requests.get` so these tests don't depend on the internet
or on any particular website staying online.

Run with:  pytest
"""

from unittest.mock import Mock, patch

import pytest
import requests

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def make_fake_response(html: str, status_code: int = 200,
                        content_type: str = "text/html; charset=utf-8"):
    """Builds a fake `requests.Response`-like object for mocking."""
    fake = Mock()
    fake.status_code = status_code
    fake.headers = {"Content-Type": content_type}
    fake.text = html
    return fake


# ---------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------

@patch("app.requests.get")
def test_analyze_happy_path(mock_get, client):
    """A normal, well-formed page should return a full, correct report."""
    html = """
    <html>
      <head>
        <title>Test Page</title>
        <meta name="description" content="A page for testing.">
      </head>
      <body>
        <h1>Welcome</h1>
        <h1>Second heading</h1>
        <img src="a.png" alt="a photo">
        <img src="b.png">
        <p>Some sample words for the word counter to count here.</p>
      </body>
    </html>
    """
    mock_get.return_value = make_fake_response(html, status_code=200)

    response = client.post("/api/analyze", json={"url": "https://example.com"})
    data = response.get_json()

    assert response.status_code == 200
    assert data["http_status"] == 200
    assert data["title"] == "Test Page"
    assert data["meta_description"] == "A page for testing."
    assert data["h1_count"] == 2
    assert data["image_count"] == 2
    assert data["images_missing_alt"] == 1
    assert data["approx_word_count"] > 0
    assert "response_time_ms" in data


# ---------------------------------------------------------------------
# Failure case 1: missing / empty URL (bad input, never reaches the network)
# ---------------------------------------------------------------------

def test_analyze_missing_url(client):
    response = client.post("/api/analyze", json={})
    data = response.get_json()

    assert response.status_code == 400
    assert "error" in data


def test_analyze_invalid_url(client):
    """A string that isn't a real URL should be rejected before we try to fetch it."""
    response = client.post("/api/analyze", json={"url": "not a url at all"})
    data = response.get_json()

    assert response.status_code == 400
    assert "error" in data


# ---------------------------------------------------------------------
# Failure case 2: the target site times out
# ---------------------------------------------------------------------

@patch("app.requests.get")
def test_analyze_timeout(mock_get, client):
    mock_get.side_effect = requests.exceptions.Timeout()

    response = client.post("/api/analyze", json={"url": "https://slow-site.example"})
    data = response.get_json()

    assert response.status_code == 504
    assert "error" in data
    assert "timed out" in data["error"].lower()


# ---------------------------------------------------------------------
# Failure case 3 (bonus): the target site isn't reachable at all
# ---------------------------------------------------------------------

@patch("app.requests.get")
def test_analyze_connection_error(mock_get, client):
    mock_get.side_effect = requests.exceptions.ConnectionError()

    response = client.post("/api/analyze", json={"url": "https://does-not-exist.example"})
    data = response.get_json()

    assert response.status_code == 502
    assert "error" in data


# ---------------------------------------------------------------------
# Failure case 4 (bonus): the URL points to something that isn't HTML
# ---------------------------------------------------------------------

@patch("app.requests.get")
def test_analyze_non_html_response(mock_get, client):
    mock_get.return_value = make_fake_response(
        html="", status_code=200, content_type="application/pdf"
    )

    response = client.post("/api/analyze", json={"url": "https://example.com/file.pdf"})
    data = response.get_json()

    assert response.status_code == 415
    assert "error" in data
