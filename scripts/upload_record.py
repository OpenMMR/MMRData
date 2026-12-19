"""Uploads files as one record to the Zenodo sandbox, with metadata from a JSON file, and publishes it.

    ZENODO_TOKEN=... python scripts/upload_record.py --metadata META.json FILE ... [--dry-run]

META.json holds Zenodo's deposit metadata (title, upload_type, description, creators, license, keywords, version,
related_identifiers, contributors …). The token needs the scopes deposit:write and deposit:actions; it is read from
the environment and never printed. Only the sandbox is used: its DOIs (10.5072/...) are not real. Prints the concept
DOI of the record.
"""
import argparse
import json
import os
import sys
from pathlib import Path

from zenodo import HOST, request


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--metadata", required=True)
    a.add_argument("files", nargs="+")
    a.add_argument("--dry-run", action="store_true", help="show what would be uploaded, upload nothing")
    args = a.parse_args(argv)
    meta = json.loads(Path(args.metadata).read_text(encoding="utf-8"))
    files = [Path(f) for f in args.files]
    missing = [str(f) for f in files if not f.is_file()]
    if missing:
        raise SystemExit(f"missing files: {missing}")
    print(f"{meta['title']}: {len(files)} files, {sum(f.stat().st_size for f in files) / 1e6:.1f} MB, licence "
          f"{meta.get('license')}")
    if args.dry_run:
        for f in files:
            print(f"  {f.name}  {f.stat().st_size / 1e6:.1f} MB")
        return 0
    token = os.environ.get("ZENODO_TOKEN", "")
    if not token:
        raise SystemExit("ZENODO_TOKEN is not set (a sandbox token with deposit:write and deposit:actions)")
    dep = request("POST", f"{HOST}/api/deposit/depositions", token, body={})
    for f in files:
        with open(f, "rb") as fh:
            request("PUT", f"{dep['links']['bucket']}/{f.name}", token, data=fh.read(), content_type="application/octet-stream")
        print(f"  uploaded {f.name}", flush=True)
    request("PUT", f"{HOST}/api/deposit/depositions/{dep['id']}", token, body={"metadata": meta})
    pub = request("POST", f"{HOST}/api/deposit/depositions/{dep['id']}/actions/publish", token)
    print(f"DOI: {pub.get('conceptdoi') or pub.get('doi')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
