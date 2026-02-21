import re

import requests


def extract_file_id(url):
    """Extract Google Drive file ID from various URL formats."""
    patterns = [
        r"/file/d/([a-zA-Z0-9_-]+)",
        r"[?&]id=([a-zA-Z0-9_-]+)",
        r"^([a-zA-Z0-9_-]{20,})$",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def get_direct_download_url(file_id):
    """Convert file ID to a direct download URL."""
    return f"https://drive.google.com/uc?export=download&id={file_id}"


def stream_file(file_id):
    """Stream a file from Google Drive, handling the large-file confirmation page.

    Yields (chunk_generator, content_type, content_length).
    """
    url = get_direct_download_url(file_id)
    session = requests.Session()
    resp = session.get(url, stream=True, allow_redirects=True)

    # Google may show a virus scan warning for large files.
    # If the response is HTML rather than audio, look for a confirm token.
    content_type = resp.headers.get("Content-Type", "")
    if "text/html" in content_type:
        # Try to find the confirm token in cookies
        for key, value in resp.cookies.items():
            if key.startswith("download_warning"):
                url = f"{url}&confirm={value}"
                resp = session.get(url, stream=True, allow_redirects=True)
                break

    content_type = resp.headers.get("Content-Type", "audio/mpeg")
    content_length = resp.headers.get("Content-Length")

    def generate():
        for chunk in resp.iter_content(chunk_size=8192):
            if chunk:
                yield chunk

    return generate, content_type, content_length
