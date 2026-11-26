#!/usr/bin/env python3
"""
Step 3: Parallel Multi-Worker 60fps Video Renderer (Playwright CDP -> FFmpeg H.264 CRF 16).
Supports 9:16 (Reels/Stories), 4:5 (Facebook Feed), and 16:9 (YouTube/Web).
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

STUDIO_DIR = Path(__file__).resolve().parent
ENGINE_HTML = STUDIO_DIR / "engine.html"
BELOW_NORMAL = 0x00004000 if os.name == "nt" else 0

FORMAT_DIMS = {
    "9x16": (1080, 1920),
    "4x5": (1080, 1350),
    "16x9": (1920, 1080),
}


def _popen_kwargs() -> dict:
    return {"creationflags": BELOW_NORMAL} if os.name == "nt" else {}


def _render_chunk(args: tuple) -> tuple[int, str, float]:
    worker_id, fmt, width, height, start_f, end_f, chunk_mp4, tl_path_str, engine_url = args
    from playwright.sync_api import sync_playwright

    t0 = time.monotonic()
    tl = json.loads(Path(tl_path_str).read_text(encoding="utf-8"))
    fps = int(tl.get("fps", 60))

    ff_cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "1",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
        "-an", chunk_mp4,
    ]
    ff = subprocess.Popen(
        ff_cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        **_popen_kwargs(),
    )
    assert ff.stdin is not None

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
        page = context.new_page()
        page.goto(engine_url, wait_until="load")
        page.evaluate("() => document.fonts.ready")
        page.evaluate("(f) => window.setFormat(f)", fmt)
        page.evaluate("(tl) => window.loadTimeline(tl)", tl)
        page.wait_for_timeout(150)

        cdp = context.new_cdp_session(page)
        count = end_f - start_f
        for i, f_idx in enumerate(range(start_f, end_f)):
            page.evaluate("(f) => window.setFrame(f)", f_idx)
            shot = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 93, "fromSurface": True})
            ff.stdin.write(base64.b64decode(shot["data"]))
            if i > 0 and i % 180 == 0:
                rate = i / max(0.01, time.monotonic() - t0)
                print(f"    [{fmt} W{worker_id}] {i}/{count} ({i*100/count:.0f}%) @ {rate:.1f} fps", flush=True)

        browser.close()

    ff.stdin.close()
    _, err = ff.communicate()
    if ff.returncode != 0:
        raise RuntimeError(f"Worker {worker_id} FFmpeg error: {err.decode('utf-8', 'replace')}")
    return worker_id, chunk_mp4, time.monotonic() - t0


def render_format(proj_dir: Path, tl: dict, fmt: str, workers: int) -> Path:
    width, height = FORMAT_DIMS[fmt]
    fps = int(tl.get("fps", 60))
    total_frames = int(tl["total_frames"])

    out_dir = proj_dir / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / f"promo_{fmt}.mp4"
    audio_path = proj_dir / "work" / "master_audio.m4a"
    tl_path = proj_dir / "work" / "timeline.json"
    cdir = proj_dir / "work" / f"_chunks_{fmt}"
    if cdir.exists():
        shutil.rmtree(cdir)
    cdir.mkdir(parents=True, exist_ok=True)

    engine_url = "file:///" + str(ENGINE_HTML.resolve()).replace("\\", "/")
    n_workers = max(1, min(workers, total_frames))
    chunk_size = (total_frames + n_workers - 1) // n_workers

    print(f"\n[Render {fmt}] {width}x{height} · {total_frames} frames @ {fps}fps ({n_workers} workers) -> {out_mp4.name}", flush=True)
    t0 = time.monotonic()

    jobs = []
    for w in range(n_workers):
        sf = w * chunk_size
        ef = min(total_frames, (w + 1) * chunk_size)
        if sf < ef:
            jobs.append((w, fmt, width, height, sf, ef, str(cdir / f"chunk_{w:02d}.mp4"), str(tl_path), engine_url))

    results: dict[int, str] = {}
    if len(jobs) == 1:
        wid, cpath, dt = _render_chunk(jobs[0])
        results[wid] = cpath
        print(f"  [{fmt}] Worker {wid} done in {dt:.1f}s", flush=True)
    else:
        with ProcessPoolExecutor(max_workers=len(jobs)) as ex:
            for fut in as_completed([ex.submit(_render_chunk, j) for j in jobs]):
                wid, cpath, dt = fut.result()
                results[wid] = cpath
                print(f"  [{fmt}] Worker {wid} done in {dt:.1f}s", flush=True)

    concat_txt = cdir / "concat.txt"
    with open(concat_txt, "w", encoding="utf-8") as cf:
        for wid in sorted(results.keys()):
            cf.write(f"file '{results[wid]}'\n")

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-threads", "2",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-i", str(audio_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "copy",
            "-movflags", "+faststart", "-shortest",
            str(out_mp4),
        ],
        check=True,
        **_popen_kwargs(),
    )
    shutil.rmtree(cdir, ignore_errors=True)
    dt = time.monotonic() - t0
    print(f"[DONE {fmt}] {out_mp4} ({out_mp4.stat().st_size/1048576:.2f} MB) in {dt:.1f}s ({total_frames/dt:.1f} fps)", flush=True)
    return out_mp4


def main() -> None:
    ap = argparse.ArgumentParser(description="Render promo videos from work/timeline.json")
    ap.add_argument("--project", required=True)
    ap.add_argument("--formats", nargs="+", default=["9x16", "4x5"], choices=list(FORMAT_DIMS.keys()))
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    proj_dir = Path(args.project).resolve()
    tl = json.loads((proj_dir / "work" / "timeline.json").read_text(encoding="utf-8"))
    for fmt in args.formats:
        render_format(proj_dir, tl, fmt, args.workers)


if __name__ == "__main__":
    main()
