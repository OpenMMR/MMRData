"""Preview pictures of a data set, drawn from its files: the setup seen from above with the sensors and their
tracks, the spectrum of the received signals, and the course of what was sensed.

    previews(files, outdir) -> (pictures, contains)

`files` are the downloaded files of one record that are in the MMR Data Format. A data set "contains" tracking
if a file holds a sensor track (a pose trajectory in /scene or pose estimates of a processing), and sensing if it
holds measurands or mode estimates over several frames.
"""
from pathlib import Path

import numpy as np

import mmrdataformat as mdf
from style.sketch import BLUE, GREEN, GREY, INK, ORANGE, PURPLE, RED, plt

LIGHT = dict(scale=0.5, length=180, randomness=1.5)            # data stay readable: little wobble


def figure(w_cm, h_cm):
    plt.xkcd(**LIGHT)
    plt.rcParams.update({"font.family": "Kalam", "font.size": 10, "path.effects": [], "svg.fonttype": "path",
                         "svg.hashsalt": "mmrdata", "lines.solid_capstyle": "round"})
    fig, ax = plt.subplots(figsize=(w_cm / 2.54, h_cm / 2.54))
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    return fig, ax


def save(fig, path):
    fig.savefig(path, bbox_inches="tight", pad_inches=0.08, metadata={"Date": None})
    plt.close(fig)


def rows(table, n):
    """Columns of a table as (n, ...) arrays; vectors stored per row may come as (n, 3)."""
    return {k: np.asarray(v) for k, v in table.items()}


def outline(part, ppr=48):
    """Closed outline of a part in its own x-y plane, or None for parts without one."""
    if part.get("type") == "coil":
        o = part.get("outline", {})
        if o.get("shape") == "circle":
            t = np.linspace(0, 2 * np.pi, ppr)
            r = float(o["diameter_m"]) / 2
            return np.column_stack([r * np.cos(t), r * np.sin(t), 0 * t])
        a, b = (float(x) for x in o.get("size_m", [0, 0]))
        return np.array([[-a / 2, -b / 2, 0], [a / 2, -b / 2, 0], [a / 2, b / 2, 0], [-a / 2, b / 2, 0], [-a / 2, -b / 2, 0]])
    if part.get("type") == "circle":
        t = np.linspace(0, 2 * np.pi, ppr)
        r = float(part["diameter_m"]) / 2
        return np.column_stack([r * np.cos(t), r * np.sin(t), 0 * t])
    return None


def tracks(tree, procs):
    """Sensor tracks: (label, positions (n, 3), kind) from pose trajectories in /scene and pose estimates."""
    out = []
    for name, s in (tree.get("scene", {}).get("sensors") or {}).items():
        pose = s.get("pose", {})
        if pose.get("@kind") in ("fixed", "trajectory") and "position_m" in pose:
            p = np.asarray(pose["position_m"]).reshape(-1, 3)
            out.append((name, p, "known"))
    for proc in procs:
        est = (proc.get("poses") or {}).get("estimates")
        if est is None or len(est.get("sensor", [])) == 0:
            continue
        r = rows(est, len(est["sensor"]))
        for name in np.unique(r["sensor"]):
            sel = r["sensor"] == name
            order = np.argsort(r["time_s"][sel])
            out.append((str(name), r["position_m"][sel][order].reshape(-1, 3), "estimated"))
    return out


def setup_view(tree, procs, path):
    fig, ax = figure(9, 8)
    for mode, fs in (tree["setup"].get("fieldSystems") or {}).items():
        parts, pl = fs.get("parts", {}), fs.get("placements", {})
        for i, name in enumerate(pl.get("name", [])):
            part = parts.get(str(pl["part"][i]), {})
            pos, axis, x = (np.asarray(pl[k][i], float) for k in ("position_m", "axis", "x"))
            o = outline(part)
            if o is None:
                ax.plot(pos[0] * 1e3, pos[1] * 1e3, "s", color=GREY, ms=5)
                continue
            R = np.column_stack([x, np.cross(axis, x), axis])
            g = (R @ o.T).T + pos
            ax.plot(g[:, 0] * 1e3, g[:, 1] * 1e3, color=BLUE, lw=1.4)
        break                                                 # one receive mode is enough for the picture
    for name, p, kind in tracks(tree, procs):
        if len(p) == 1:
            ax.plot(p[0, 0] * 1e3, p[0, 1] * 1e3, "o", color=RED, ms=7, mec=INK, mew=1.2)
            ax.annotate(name, (p[0, 0] * 1e3, p[0, 1] * 1e3), xytext=(6, 6), textcoords="offset points", fontsize=9)
        else:
            col = PURPLE if kind == "estimated" else GREY
            ax.plot(p[:, 0] * 1e3, p[:, 1] * 1e3, color=col, lw=1.6, ls="-" if kind == "estimated" else "--")
            ax.plot(p[-1, 0] * 1e3, p[-1, 1] * 1e3, "o", color=col, ms=4)
    # Limits: the coils, and the tracks without their outliers (failed frames of a tracking method).
    lim = [np.array(ax.dataLim.get_points())]
    coil_lim = np.array([[np.inf, np.inf], [-np.inf, -np.inf]])
    for line in ax.lines:
        if line.get_color() == BLUE:
            xy = np.column_stack(line.get_data())
            coil_lim = np.array([np.minimum(coil_lim[0], xy.min(0)), np.maximum(coil_lim[1], xy.max(0))])
    pts = [np.column_stack(l.get_data()) for l in ax.lines if l.get_color() != BLUE]
    lo, hi = coil_lim
    if pts:
        P = np.vstack(pts)
        lo, hi = np.minimum(lo, np.nanquantile(P, 0.02, axis=0)), np.maximum(hi, np.nanquantile(P, 0.98, axis=0))
    if np.all(np.isfinite([lo, hi])):
        m = 0.05 * (hi - lo).max()
        ax.set_xlim(lo[0] - m, hi[0] + m)
        ax.set_ylim(lo[1] - m, hi[1] + m)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("x / mm")
    ax.set_ylabel("y / mm")
    ax.set_title("setup from above", fontsize=11)
    save(fig, path)


def spectrum(tree, path, max_frames=50):
    data = (tree.get("rx", {}).get("data") or {})
    if not data:
        return False
    x = np.asarray(next(iter(data.values())), float)          # NumPy order (F, C, S)
    x = x[:max_frames]
    fs = float(tree["rx"]["samplingFrequency_Hz"])
    w = np.hanning(x.shape[-1])
    S = np.abs(np.fft.rfft((x - x.mean(axis=-1, keepdims=True)) * w, axis=-1)).mean(axis=(0, 1))
    f = np.fft.rfftfreq(x.shape[-1], 1 / fs)
    nominal = []
    for name, s in (tree.get("scene", {}).get("sensors") or {}).items():
        p = s.get("parameters", {})
        for m, n, v in zip(p.get("mode", []), p.get("name", []), p.get("value", [])):
            if n == "fNat_Hz" and np.isfinite(v):
                nominal.append((str(m), float(v)))
    fmax = min(fs / 2, 2.5 * max(v for _, v in nominal)) if nominal else fs / 2
    sel = (f > 0) & (f <= fmax)
    unit, scale = ("kHz", 1e3) if fmax > 5e3 else ("Hz", 1.0)
    fig, ax = figure(10, 6)
    ax.semilogy(f[sel] / scale, S[sel], color=PURPLE, lw=1.2)
    for k, (m, v) in enumerate(sorted(set(nominal), key=lambda e: e[1])):
        ax.axvline(v / scale, color=ORANGE, lw=1.0, ls=(0, (3, 3)))
        ax.annotate(m, (v / scale, 1), xycoords=("data", "axes fraction"), xytext=(4, -12 - 12 * k),
                    textcoords="offset points", fontsize=9, color=ORANGE)       # stacked: modes may lie close
    ax.set_xlabel(f"frequency / {unit}")
    ax.set_ylabel("magnitude")
    ax.set_yticks([])
    ax.set_title("received spectrum", fontsize=11)
    save(fig, path)
    return True


def sensing(procs, path):
    """The measurands over time, or else the natural frequencies of the modes; False if there is neither."""
    series = []
    for proc in procs:
        t = proc.get("sensing")
        if t is not None and len(t.get("sensor", [])) > 1:
            r = rows(t, len(t["sensor"]))
            for key in sorted({(str(s), str(q), str(u)) for s, q, u in zip(r["sensor"], r["quantity"], r["unit"])}):
                sel = (r["sensor"] == key[0]) & (r["quantity"] == key[1])
                series.append((f"{key[1]} of {key[0]}", key[2], r["time_s"][sel], r["value"][sel]))
    if not series:
        for proc in procs:
            t = (proc.get("modes") or {}).get("estimates")
            if t is not None and len(t.get("sensor", [])) > 2:
                r = rows(t, len(t["sensor"]))
                for s, m in sorted({(str(a), str(b)) for a, b in zip(r["sensor"], r["mode"])}):
                    sel = (r["sensor"] == s) & (r["mode"] == m)
                    series.append((f"fNat of {s}/{m}", "Hz", r["time_s"][sel], r["fNat_Hz"][sel]))
    if not series:
        return False
    fig, ax = figure(10, 6)
    colours = [GREEN, PURPLE, ORANGE, BLUE]
    by_time = all(np.isfinite(t).all() for _, _, t, _ in series)
    lo, hi = [], []
    for i, (label, unit, t, v) in enumerate(series[:4]):
        x = t if by_time else np.arange(len(v))           # without recorded times: in frame order
        o = np.argsort(x)
        ax.plot(x[o], v[o], color=colours[i % 4], lw=1.2, label=f"{label} / {unit}")
        lo.append(np.nanquantile(v, 0.02)); hi.append(np.nanquantile(v, 0.98))
    span = max(hi) - min(lo)
    if np.isfinite(span) and span > 0:                    # outliers of a method do not hide the course
        ax.set_ylim(min(lo) - 0.1 * span, max(hi) + 0.1 * span)
    ax.set_xlabel("time / s" if by_time else "frame")
    if len(series) == 1:
        ax.set_ylabel(f"{series[0][0].split(' of ')[0]} / {series[0][1]}")
    else:
        ax.legend(fontsize=8, frameon=False)
    ax.set_title("sensing", fontsize=11)
    save(fig, path)
    return True


def previews(files, outdir):
    """Draws the previews of one data set into outdir; returns (pictures, contains)."""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    measurements, processings = {}, []
    for f in files:
        try:
            t = mdf.read(f, strict=False).tree
        except Exception:                                      # noqa: BLE001 - an unreadable file has no preview
            continue
        if "processings" in t:
            processings.append(t)
        elif "measurement" in t and "rx" in t:
            measurements[str(t["measurement"]["id"])] = (Path(f).name, t)
    if not measurements:
        return [], []
    mid, (name, tree) = next(iter(measurements.items()))
    procs = [p for t in processings for p in t["processings"].values() if str(p.get("measurement")) == mid]
    pictures = []
    setup_view(tree, procs, outdir / "setup.svg")
    pictures.append({"file": "setup.svg", "caption": f"Setup from above with the sensors ({name})"})
    if spectrum(tree, outdir / "spectrum.svg"):
        pictures.append({"file": "spectrum.svg", "caption": f"Spectrum of the received signals ({name})"})
    contains = kinds(tree, procs)
    if "sensing" in contains and sensing(procs, outdir / "sensing.svg"):
        pictures.append({"file": "sensing.svg", "caption": f"What was sensed over time ({name})"})
    return pictures, contains


def kinds(tree, procs):
    """What the data set holds: tracking (a sensor track) and/or sensing."""
    contains = []
    if any(kind == "estimated" or len(p) > 1 for _, p, kind in tracks(tree, procs)):
        contains.append("tracking")
    # Mode estimates over frames count as sensing only in frames meant for sensing: tracking estimates the
    # frequency on the way.
    sensing_frames = any(ft.get("@purpose") == "sensing" for ft in (tree["sequence"].get("frameTypes") or {}).values())
    if any(len((p.get("sensing") or {}).get("sensor", [])) > 0 or
           (sensing_frames and len(((p.get("modes") or {}).get("estimates") or {}).get("sensor", [])) > 2) for p in procs):
        contains.append("sensing")
    return contains
