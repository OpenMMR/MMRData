"""Requests to the Zenodo sandbox's deposit API (the only Zenodo the upload scripts write to)."""
import json
import urllib.error
import urllib.request

HOST = "https://sandbox.zenodo.org"


def request(method, url, token, body=None, data=None, content_type="application/json"):
    headers = {"Authorization": f"Bearer {token}", "User-Agent": "MMRData-sandbox-upload"}
    if body is not None:
        data = json.dumps(body).encode()
    if data is not None:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            text = r.read()
            return json.loads(text) if text else {}
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {url}: HTTP {e.code}: {e.read().decode(errors='replace')[:500]}") from None
