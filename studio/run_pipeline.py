#!/usr/bin/env python3
"""
One-command Promo Video Pipeline Runner:
  python studio/run_pipeline.py --project examples/clb-ai-demo --formats 9x16 4x5
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

STUDIO_DIR = Path(__file__).resolve().parent


def run_step(script_name: str, extra_args: list[str]) -> None:
    cmd = [sys.executable, str(STUDIO_DIR / script_name), *extra_args]
    print(f"\n>>> Running {script_name} {' '.join(extra_args)}", flush=True)
    subprocess.run(cmd, check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="End-to-end 60fps Promo Video Studio Runner")
    ap.add_argument("--project", required=True, help="Project directory containing project.json")
    ap.add_argument("--formats", nargs="+", default=["9x16", "4x5"], choices=["9x16", "4x5", "16x9"])
    ap.add_argument("--engine", choices=["auto", "vieneu", "edge"], default="auto", help="TTS engine")
    ap.add_argument("--voice", default="", help="Override TTS voice preset")
    ap.add_argument("--fps", type=int, default=0, help="Override FPS (default 60 from project.json)")
    ap.add_argument("--workers", type=int, default=4, help="Parallel Playwright render workers")
    ap.add_argument("--skip-voice", action="store_true", help="Reuse existing voice_raw WAVs")
    args = ap.parse_args()

    proj = str(Path(args.project).resolve())

    if not args.skip_voice:
        v_args = ["--project", proj, "--engine", args.engine]
        if args.voice:
            v_args += ["--voice", args.voice]
        run_step("gen_voice.py", v_args)

    a_args = ["--project", proj]
    if args.fps:
        a_args += ["--fps", str(args.fps)]
    run_step("master_audio.py", a_args)

    run_step("render_video.py", ["--project", proj, "--formats", *args.formats, "--workers", str(args.workers)])
    run_step("verify_video.py", ["--project", proj, "--formats", *args.formats])

    print(f"\n[ALL DONE] Outputs ready in: {Path(proj) / 'output'}", flush=True)


if __name__ == "__main__":
    main()
