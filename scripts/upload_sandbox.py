"""Upload files in the MMR Data Format as test records to the Zenodo sandbox and write their catalogue entries.

    ZENODO_TOKEN=... python scripts/upload_sandbox.py [FILE ...] [--dry-run] [--no-entries]

Without files, the three example measurements of the format repository next to this one are uploaded. Each file
becomes a record of its own (CC BY 4.0, upload type dataset), is published, and gets an entry
datasets/test-<name>.md with purpose "test". The token needs the scopes deposit:write and deposit:actions; it is
read from the environment and never printed. Only the sandbox is used: its DOIs (10.5072/...) are not real.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import summarize  # noqa: E402

HOST = "https://sandbox.zenodo.org"
ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT.parent / "MMRDataFormat" / "examples"
DEFAULT_FILES = ["torsion-array4.mmr", "lc-array4.mmr", "magnetoelastic-array4.mmr"]
SETUP = "2 × 2 planar array of 25 mm square coils that transmit and receive"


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


def metadata(path, info):
    sensors = ", ".join(f"{k} (profile {v})" for k, v in (info.get("sensors") or {}).items())
    return {
        "upload_type": "dataset",
        "title": f"MMR Data Format example: {path.stem} (test record)",
        "creators": [{"name": "OpenMMR"}],
        "description": (
            f"<p>Test record for the MMRData catalogue: the example file <code>{path.name}</code> of the "
            "MMR Data Format (draft 0.3), https://github.com/OpenMMR/MMRDataFormat.</p>"
            f"<p>Sensors: {sensors or 'none'}; {info.get('frames', 0)} frames at "
            f"{(info.get('samplingFrequency_Hz') or 0) / 1e3:g} kHz. Synthetic or simulated data, no measurement.</p>"),
        "license": "cc-by-4.0",
        "access_right": "open",
        "keywords": ["MMR Data Format", "magneto-mechanical resonator", "wireless magnetic sensor", "test"],
        "version": "0.3-draft",
    }


def entry(path, info, doi, title):
    profiles = sorted({p for p in (info.get("sensors") or {}).values() if p})
    def q(s):                                        # a JSON string is a YAML string, colons included
        return json.dumps(s, ensure_ascii=False)
    return (f"---\ndoi: {doi}\ntitle: {q(title)}\npurpose: [test]\nsensors: [{', '.join(profiles)}]\n"
            f"setup: {q(SETUP)}\ncontact: {q('OpenMMR, https://github.com/OpenMMR/MMRData/issues')}\n---\n"
            f"Test entry for the preview of the catalogue: the example file `{path.name}` of the MMR Data Format, "
            "uploaded to the Zenodo sandbox. Synthetic or simulated data, no measurement.\n")


def upload(path, token):
    info = summarize(path)
    if not info["valid"]:
        raise SystemExit(f"{path}: not valid: {info['problems'][:3]}")
    dep = request("POST", f"{HOST}/api/deposit/depositions", token, body={})
    with open(path, "rb") as f:
        request("PUT", f"{dep['links']['bucket']}/{path.name}", token, data=f.read(),
                content_type="application/octet-stream")
    meta = metadata(path, info)
    request("PUT", f"{HOST}/api/deposit/depositions/{dep['id']}", token, body={"metadata": meta})
    pub = request("POST", f"{HOST}/api/deposit/depositions/{dep['id']}/actions/publish", token)
    doi = pub.get("conceptdoi") or pub.get("doi")
    return info, doi, meta["title"]


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("files", nargs="*")
    a.add_argument("--dry-run", action="store_true", help="check the files and show the metadata, upload nothing")
    a.add_argument("--no-entries", action="store_true", help="do not write catalogue entries")
    args = a.parse_args(argv)
    files = [Path(f) for f in args.files] or [EXAMPLES / f for f in DEFAULT_FILES]
    if args.dry_run:
        for p in files:
            info = summarize(p)
            print(json.dumps({"file": str(p), "valid": info["valid"], "metadata": metadata(p, info)}, indent=2))
            print(entry(p, info, "10.5072/zenodo.N", metadata(p, info)["title"]))
        return 0
    token = os.environ.get("ZENODO_TOKEN", "")
    if not token:
        raise SystemExit("ZENODO_TOKEN is not set (a sandbox token with deposit:write and deposit:actions)")
    for p in files:
        info, doi, title = upload(p, token)
        print(f"{p.name}: {doi}")
        if not args.no_entries:
            out = ROOT / "datasets" / f"test-{p.stem}.md"
            out.write_text(entry(p, info, doi, title), encoding="utf-8")
            print(f"  entry: {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
