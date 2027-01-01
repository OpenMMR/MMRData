"""Check catalogue entries against their Zenodo records and the files in them.

    python scripts/check.py [datasets/<slug>.md ...] [--max-download-mb 1000] [--summary summary.md]

Without arguments every entry in datasets/ is checked. For each entry the record is fetched from Zenodo
(zenodo.org for DOIs 10.5281/..., the sandbox for 10.5072/...), its access and licence are checked, files in the
MMR Data Format (.mmr; .h5 of earlier drafts) are downloaded up to the size limit and validated, and what was found is written to
generated/<slug>.json. Exit status 1 if any entry has a problem.
"""
import argparse
import json
import re
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import h5py
import numpy as np
import yaml

import mmrdataformat as mdf
from previews import previews

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ["doi", "title", "sensors", "group", "setup", "contact"]
# Purposes the files do not show; whether a data set holds tracking or sensing is read from the files (contains).
PURPOSES = {"calibration", "characterisation", "simulation", "benchmark", "test"}
LICENCES = {"cc-by-4.0": "CC BY 4.0", "cc0-1.0": "CC0 1.0", "cc-by-nc-4.0": "CC BY-NC 4.0"}
# names of further licences, for citations of linked records (not accepted for entries)
LICENCE_NAMES = {**LICENCES, "cc-by-sa-4.0": "CC BY-SA 4.0", "cc-by-nd-4.0": "CC BY-ND 4.0",
                 "cc-by-nc-sa-4.0": "CC BY-NC-SA 4.0", "cc-by-nc-nd-4.0": "CC BY-NC-ND 4.0"}
HOSTS = {"10.5281": "https://zenodo.org", "10.5072": "https://sandbox.zenodo.org"}
FORMAT_SUFFIXES = (".mmr", ".h5")
USER_AGENT = "MMRData-catalogue-check (https://github.com/OpenMMR/MMRData)"


def read_entry(path):
    """Front matter and description of an entry."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise ValueError("no front matter (--- ... ---) at the top")
    return yaml.safe_load(m.group(1)) or {}, m.group(2).strip()


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def fetch_record(doi):
    """The Zenodo record of a DOI; a concept DOI gives its newest version."""
    m = re.fullmatch(r"(10\.\d+)/zenodo\.(\d+)", doi)
    if not m or m.group(1) not in HOSTS:
        raise ValueError(f"{doi}: not a Zenodo DOI (10.5281/zenodo.N, or 10.5072/zenodo.N in the sandbox)")
    host, recid = HOSTS[m.group(1)], m.group(2)
    try:
        return host, get_json(f"{host}/api/records/{recid}")
    except urllib.error.HTTPError as e:
        if e.code not in (301, 302, 404, 410):
            raise
    return host, get_json(f"{host}/api/records/{recid}/versions/latest")


def cite(doi):
    """Creators, title, year and licence of a DOI on Zenodo; only the DOI for other DOIs or when Zenodo fails."""
    try:
        _, rec = fetch_record(doi)
    except Exception:                                              # noqa: BLE001 - a citation without details
        return {"doi": doi}
    m = rec.get("metadata", {})
    return {"doi": doi, "creators": [c.get("name") for c in m.get("creators", [])], "title": m.get("title"),
            "year": str(m.get("publication_date", ""))[:4], "licence": LICENCE_NAMES.get(licence_id(m), licence_id(m))}


def licence_id(meta):
    lic = meta.get("license") or {}
    if isinstance(lic, dict):
        return lic.get("id", "")
    return str(lic)


def file_entries(record):
    """(name, size, download URL) of each file of a record."""
    out = []
    for f in record.get("files", []):
        name = f.get("key") or f.get("filename")
        url = (f.get("links") or {}).get("self") or (f.get("links") or {}).get("download")
        out.append((name, int(f.get("size", 0)), url))
    return out


def text(v):
    return v.decode() if isinstance(v, bytes) else str(v)


def summarize(path):
    """What a file in the MMR Data Format holds, read from the file itself."""
    problems = mdf.validate(path)
    out = {"valid": not problems, "problems": problems[:20]}
    with h5py.File(path, "r") as f:
        out["format"], out["version"] = text(f.attrs.get("format", "")), text(f.attrs.get("version", ""))
        if out["format"] == "mmr-measurement":
            # the measurement system: /measurement/system, else the name of the setup
            sysname = text(f["measurement/system"][()]) if "measurement/system" in f else ""
            out["system"] = sysname or text(f["setup"].attrs.get("name", "")) if "setup" in f else sysname
            sensors = f.get("scene/sensors")
            out["sensors"] = {}
            for name in (sensors.keys() if sensors is not None else []):
                d = sensors[name].get("design")
                out["sensors"][name] = text(d.attrs.get("profile", "")) if d is not None else ""
            frames = f.get("rx/frames/start_s")
            out["frames"] = int(frames.shape[0]) if frames is not None else 0
            fs = f.get("rx/samplingFrequency_Hz")
            out["samplingFrequency_Hz"] = float(np.asarray(fs)) if fs is not None else None
            if frames is not None and frames.shape[0] > 1:
                out["duration_s"] = float(np.max(frames[()]) - np.min(frames[()]))
            fsys = f.get("setup/fieldSystems")
            out["receiveModes"] = sorted(fsys.keys()) if fsys is not None else []
    return out


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=600) as r, open(dest, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)


def check_entry(path, max_bytes):
    slug = path.stem
    problems, report = [], {"slug": slug}
    try:
        meta, description = read_entry(path)
    except Exception as e:                                         # noqa: BLE001 - reported, not raised
        return {"slug": slug, "problems": [f"entry: {e}"]}
    for k in REQUIRED:
        if not meta.get(k):
            problems.append(f"entry: field {k} is missing")
    if not description:
        problems.append("entry: the description is empty")
    for p in meta.get("purpose") or []:
        if p in ("tracking", "sensing"):
            problems.append(f"entry: purpose {p} is read from the files; leave it out")
        elif p not in PURPOSES:
            problems.append(f"entry: purpose {p} is not one of {sorted(PURPOSES)}")
    report["entry"] = meta
    if not meta.get("doi"):
        report["problems"] = problems
        return report

    try:
        host, rec = fetch_record(str(meta["doi"]))
    except Exception as e:                                         # noqa: BLE001
        report["problems"] = problems + [f"zenodo: {e}"]
        return report
    m = rec.get("metadata", {})
    lic = licence_id(m)
    access = m.get("access_right") or (rec.get("access") or {}).get("record")
    report["zenodo"] = {
        "host": host, "doi": rec.get("doi"), "conceptdoi": rec.get("conceptdoi"), "url": (rec.get("links") or {}).get("self_html") or f"{host}/records/{rec.get('id')}",
        "title": m.get("title"), "creators": [c.get("name") for c in m.get("creators", [])],
        "publication_date": m.get("publication_date"), "version": m.get("version"),
        "licence": LICENCES.get(lic, lic), "access": access, "sandbox": host != "https://zenodo.org",
        "files": [{"name": n, "size": s} for n, s, _ in file_entries(rec)],
        "contributors": [{"name": c.get("name"), "type": c.get("type")} for c in m.get("contributors", [])],
    }
    # the original of derived data and linked records, for the citation on the entry page
    for key, dois in (("derivedFrom", [meta.get("derivedFrom")]), ("related", meta.get("related") or [])):
        cited = [cite(str(d)) for d in dois if d]
        report[key] = cited[0] if key == "derivedFrom" and cited else (cited if key == "related" else None)
    if access not in ("open", "public"):
        problems.append(f"zenodo: access is {access}, not open")
    if lic not in LICENCES:
        problems.append(f"zenodo: licence {lic or 'none'} is not one of {', '.join(LICENCES.values())}")

    checked, total, local = [], 0, []
    with tempfile.TemporaryDirectory() as tmp:
        selected = set(meta.get("files") or [])                # an entry may cover only some files of a record
        for name, size, url in file_entries(rec):
            if selected and name not in selected:
                checked.append({"name": name, "size": size, "checked": False, "reason": "not part of this entry"})
                continue
            if not name.endswith(FORMAT_SUFFIXES):
                continue
            if total + size > max_bytes:
                checked.append({"name": name, "size": size, "checked": False, "reason": "over the size limit"})
                continue
            total += size
            dest = Path(tmp) / Path(name).name
            try:
                download(url, dest)
                s = summarize(dest)
            except Exception as e:                                 # noqa: BLE001
                s = {"valid": False, "problems": [f"cannot read: {e}"]}
            checked.append({"name": name, "size": size, "checked": True, **s})
            if s.get("valid"):
                local.append(dest)
        try:
            report["pictures"], report["contains"] = previews(local, ROOT / "generated" / "previews" / slug)
        except Exception as e:                                     # noqa: BLE001 - a data set without pictures is still listed
            report["pictures"], report["contains"] = [], []
            print(f"{slug}: no previews: {e}", file=sys.stderr)
    report["files"] = checked
    names = {n for n, _, _ in file_entries(rec)}
    for f in meta.get("files") or []:
        if f not in names:
            problems.append(f"entry: file {f} is not in the record")
    if not any(c.get("checked") for c in checked):
        problems.append("files: no file in the MMR Data Format was checked")
    for c in checked:
        if c.get("checked") and not c.get("valid"):
            problems.append(f"files: {c['name']} is not valid: " + "; ".join(c.get("problems", [])[:3]))
    found = sorted({p for c in checked for p in (c.get("sensors") or {}).values() if p})
    report["profiles"] = found
    systems = sorted({c["system"] for c in checked if c.get("system")})
    report["system"] = meta.get("system") or ", ".join(systems)
    claimed = sorted(set(meta.get("sensors") or []))
    if found and claimed != found:
        problems.append(f"entry: sensors {claimed} differ from the profiles in the files {found}")
    report["problems"] = problems
    return report


def finite(x):
    """x with every non-finite number as None: JSON has no NaN (the site's parser rejects it)."""
    if isinstance(x, dict):
        return {k: finite(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [finite(v) for v in x]
    if isinstance(x, float) and not np.isfinite(x):
        return None
    return x


def markdown(reports):
    lines = ["## Catalogue check", ""]
    for r in reports:
        z = r.get("zenodo", {})
        ok = "✅" if not r["problems"] else "❌"
        lines.append(f"### {ok} {r['slug']}")
        if r.get("contains"):
            lines.append(f"- contains: {', '.join(r['contains'])}")
        if z:
            lines.append(f"- Zenodo{' sandbox' if z.get('sandbox') else ''}: [{z.get('title')}]({z.get('url')}), "
                         f"{z.get('licence')}, {z.get('access')}")
        for c in r.get("files", []):
            if c.get("reason") == "not part of this entry":
                continue
            if c.get("checked") and c.get("format") in ("mmr-results", "mmr-fieldsystem", "mmr-coils"):
                lines.append(f"- `{c['name']}`: {'valid' if c.get('valid') else 'NOT valid'} {c['format']} {c['version']}")
            elif c.get("checked"):
                sens = ", ".join(f"{k} ({v})" for k, v in (c.get("sensors") or {}).items())
                lines.append(f"- `{c['name']}`: {'valid' if c.get('valid') else 'NOT valid'} "
                             f"{c.get('format', '')} {c.get('version', '')}; frames {c.get('frames', '–')}, "
                             f"sensors: {sens or '–'}")
            else:
                lines.append(f"- `{c['name']}`: not checked ({c.get('reason')})")
        for p in r["problems"]:
            lines.append(f"- problem: {p}")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("entries", nargs="*")
    a.add_argument("--max-download-mb", type=float, default=1000)
    a.add_argument("--summary", help="write a Markdown summary to this file")
    args = a.parse_args(argv)
    paths = [Path(p) for p in args.entries] or sorted((ROOT / "datasets").glob("*.md"))
    paths = [p for p in paths if not p.name.startswith("_")]
    out = ROOT / "generated"
    out.mkdir(exist_ok=True)
    reports = []
    for p in paths:
        r = check_entry(p, args.max_download_mb * 1e6)
        (out / f"{r['slug']}.json").write_text(json.dumps(finite(r), indent=2, default=str), encoding="utf-8")
        reports.append(r)
        print(f"{r['slug']}: {'ok' if not r['problems'] else '; '.join(r['problems'])}")
    md = markdown(reports)
    if args.summary:
        Path(args.summary).write_text(md, encoding="utf-8")
    return 1 if any(r["problems"] for r in reports) else 0


if __name__ == "__main__":
    sys.exit(main())
