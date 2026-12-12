"""Selective visual evidence: which ad assets a case needs, and compact frames/images for them.

Vision is used only when the question is about what an ad shows (opening shot, still, frame, timestamp, ...)
and only for the ads that matter to the answer (funded, named in the question, or in a visible comparison).
Videos are sampled at the start of their reported segments (at most 4 frames); images are downscaled.
Every selected asset records why it was included. Missing or unreadable media is skipped, never fatal.
"""
from __future__ import annotations

import hashlib
import io
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

VISUAL_WORDS = re.compile(r"\b(video|videos|image|images|still|stills|photo|frame|frames|opening|shot|shots|scene|"
                          r"visual|visuals|thumbnail|timestamp|crop|clip|seconds?|cup|cups|logo|picture|framing|"
                          r"on-screen|onscreen|first \d+ seconds)\b", re.I)
MAX_ASSETS, MAX_FRAMES, MAX_SIDE = 3, 4, 768


@dataclass
class Asset:
    ad_id: str
    path: str                  # dataset-relative media path
    kind: str                  # "video" | "image"
    reason: str
    timestamps_ms: list[int]


def wants_vision(question: str) -> bool:
    return bool(VISUAL_WORDS.search(question or ""))


def select_assets(ds, req: dict, ev: dict, res: dict, comps: list[dict]) -> list[Asset]:
    """Pick at most MAX_ASSETS campaign ads whose visuals the answer depends on, each with a reason."""
    if not wants_vision(req["question"]):
        return []
    ordered: list[tuple[str, str]] = []
    named = re.findall(r"\bad_\d+\b", req["question"])
    for a in named:
        ordered.append((a, "named in the question"))
    for s, a, _ in res["chosen"].allocations:
        ordered.append((a, "funded in the deterministic plan; the creative recommendation targets it"))
    for c in comps:
        for ar in c.get("arm_results", []):
            for a in ar.get("ad_ids", []):
                ordered.append((a, f"arm {ar.get('arm_id')} of completed comparison {c.get('comparison_id')}"))
    for p in ev["pairs"]:
        if p.eligible and p.ad_source == "campaign":
            ordered.append((p.ad_id, "eligible campaign ad in this case"))
    out, seen = [], set()
    for ad_id, why in ordered:
        if ad_id in seen or len(out) >= MAX_ASSETS:
            continue
        ad = ds.ads.get(ad_id)
        if not ad or ad.get("ad_source") != "campaign" or not ad.get("media_path"):
            continue
        seen.add(ad_id)
        kind = "video" if ad["media_path"].lower().endswith((".mp4", ".mov", ".webm")) else "image"
        ts: list[int] = []
        if kind == "video":
            starts = sorted({s["segment_start_ms"] for d in ds.ad_deliveries(ad_id, req["as_of"])
                             for s in ds.segments(d["delivery_id"], req["as_of"])})
            ts = (starts or [0, 3000, 6000, 9000])[:MAX_FRAMES]
            why += f"; frames at reported segment starts {[t / 1000 for t in ts]}s" if starts else "; frames at 0/3/6/9s"
        out.append(Asset(ad_id, ad["media_path"], kind, why, ts))
    return out


def _downscale_jpeg(data: bytes) -> bytes:
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    im = im.convert("RGB")
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=80)
    return buf.getvalue()


def load_asset_images(dataset_root: Path, asset: Asset, cache_dir: Path | None = None) -> tuple[list[tuple[str, bytes]], str | None]:
    """Return [(label, jpeg_bytes)] for the asset, or ([], reason) when it cannot be read."""
    src = Path(dataset_root) / asset.path
    if not src.exists():
        return [], f"media file missing: {asset.path}"
    out = []
    try:
        if asset.kind == "image":
            out.append((f"{asset.ad_id} image", _cached(cache_dir, src, -1, lambda: _downscale_jpeg(src.read_bytes()))))
        else:
            for t in asset.timestamps_ms:
                def grab(t=t):
                    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t / 1000:.3f}", "-i", str(src), "-frames:v", "1",
                                        "-f", "image2pipe", "-vcodec", "mjpeg", "-"], capture_output=True, timeout=60)
                    if r.returncode != 0 or not r.stdout:
                        raise RuntimeError(r.stderr.decode(errors="replace")[:200] or "no frame")
                    return _downscale_jpeg(r.stdout)
                try:
                    out.append((f"{asset.ad_id} frame @{t / 1000:.1f}s", _cached(cache_dir, src, t, grab)))
                except Exception:  # noqa: BLE001 - a frame past the end is skipped
                    continue
    except Exception as e:  # noqa: BLE001
        return [], f"media unreadable: {type(e).__name__}"
    return out, None if out else "no frames could be extracted"


def _cached(cache_dir: Path | None, src: Path, t: int, make) -> bytes:
    if not cache_dir:
        return make()
    h = hashlib.sha256(f"{src.resolve()}|{src.stat().st_size}|{t}|{MAX_SIDE}".encode()).hexdigest()[:24]
    p = cache_dir / f"{h}.jpg"
    if p.exists():
        return p.read_bytes()
    data = make()
    cache_dir.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return data
