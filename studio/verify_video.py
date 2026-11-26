#!/usr/bin/env python3
"""
Step 4: Automated Video QC & Contact Sheet Generator.
- Audits codec, resolution, fps, duration, and audio sample rate via ffprobe.
- Measures true EBU R128 loudness (LUFS / LRA / Peak) via FFmpeg ebur128.
- Renders a clean Contact Sheet JPEG (1 frame per scene/beat) for instant visual inspection.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw

BELOW_NORMAL = 0x00004000 if os.name == "nt" else 0


def _popen_kwargs() -> dict:
    return {"creationflags": BELOW_NORMAL} if os.name == "nt" else {}


def verify_mp4(mp4: Path, tl: dict, out_dir: Path, fmt: str) -> Path:
    print(f"\n================ QC VERIFY: {mp4.name} ================")
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(mp4)],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    meta = json.loads(p.stdout)
    fmt_m = meta["format"]
    print(f"FORMAT: {fmt_m.get('format_name')} | DUR: {float(fmt_m.get('duration', 0)):.2f}s | SIZE: {int(fmt_m['size'])/1048576:.2f} MB")
    w_vid, h_vid = 1080, 1920
    for s in meta["streams"]:
        if s.get("codec_type") == "video":
            w_vid, h_vid = int(s.get("width", 1080)), int(s.get("height", 1920))
        print(f"STREAM: {s.get('codec_type')} {s.get('codec_name')} {s.get('width')}x{s.get('height')} fps={s.get('avg_frame_rate')} sr={s.get('sample_rate')} ch={s.get('channels')}")

    p2 = subprocess.run(
        ["ffmpeg", "-hide_banner", "-threads", "2", "-i", str(mp4), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        **_popen_kwargs(),
    )
    for l in p2.stderr.splitlines():
        if any(k in l for k in ["I:", "LRA:", "Peak:"]) and "Parsed_ebur128" not in l:
            print("LOUDNESS:", l.strip())

    # Contact sheet thumbnail dimensions matching aspect ratio
    tw = 360
    th = int(round(tw * h_vid / max(1, w_vid)))
    tmp_dir = out_dir / f"_qc_{fmt}"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    samples = []
    for sc in tl["scenes"]:
        if sc.get("image_b_url"):
            samples.append((round(sc["start"] + sc["duration"] * 0.25, 2), f"{sc['id']}_a"))
            samples.append((round(sc["start"] + sc["duration"] * 0.78, 2), f"{sc['id']}_b"))
        else:
            samples.append((round(sc["start"] + sc["duration"] * 0.56, 2), sc["id"]))

    thumbs = []
    for i, (ts, label) in enumerate(samples):
        jpg = tmp_dir / f"f_{i:02d}.jpg"
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2",
                "-ss", str(ts), "-i", str(mp4), "-frames:v", "1",
                "-vf", f"scale={tw}:{th}", "-q:v", "3", str(jpg),
            ],
            check=True,
            **_popen_kwargs(),
        )
        thumbs.append((ts, label, jpg))

    cols = min(4, len(thumbs))
    rows = max(1, math.ceil(len(thumbs) / cols))
    canvas = Image.new("RGB", (cols * tw, rows * th), (6, 12, 22))
    draw = ImageDraw.Draw(canvas)
    for i, (ts, label, jpg) in enumerate(thumbs):
        im = Image.open(jpg)
        r, c = divmod(i, cols)
        x, y = c * tw, r * th
        canvas.paste(im, (x, y))
        draw.rectangle([x + 6, y + 6, x + 230, y + 30], fill=(0, 0, 0))
        draw.text((x + 12, y + 10), f"{ts:05.1f}s | {label}", fill=(255, 220, 70))

    sheet = out_dir / f"contact_sheet_{fmt}.jpg"
    canvas.save(sheet, quality=88)
    print(f"CONTACT SHEET: {sheet}")
    return sheet


def main() -> None:
    ap = argparse.ArgumentParser(description="Verify rendered MP4s and produce QC contact sheets")
    ap.add_argument("--project", required=True)
    ap.add_argument("--formats", nargs="+", default=["9x16", "4x5"])
    args = ap.parse_args()

    proj_dir = Path(args.project).resolve()
    tl = json.loads((proj_dir / "work" / "timeline.json").read_text(encoding="utf-8"))
    out_dir = proj_dir / "output"
    for fmt in args.formats:
        mp4 = out_dir / f"promo_{fmt}.mp4"
        if mp4.is_file():
            verify_mp4(mp4, tl, out_dir, fmt)


if __name__ == "__main__":
    main()
