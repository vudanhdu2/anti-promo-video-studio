#!/usr/bin/env python3
"""
Step 1: Vietnamese Studio Voiceover Generator.
- Default engine: VieNeu-TTS v3 Turbo (48kHz ONNX — natural studio Vietnamese, runs smoothly on CPU or GPU).
- Optional draft engine: edge-tts (only when explicitly requested with --engine edge).
- Automatically caches each line by (engine, voice, text) hash so editing 1 scene doesn't re-synthesize unchanged lines!
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

BELOW_NORMAL = 0x00004000 if os.name == "nt" else 0


def _popen_kwargs() -> dict:
    return {"creationflags": BELOW_NORMAL} if os.name == "nt" else {}


def clean_for_vieneu(text: str) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    while clean and clean[-1] in "?!？！…":
        clean = clean[:-1].rstrip()
    if clean and clean[-1] not in ".。":
        clean += "."
    return clean


def line_hash(engine: str, voice: str, text: str) -> str:
    return hashlib.sha256(f"{engine}|{voice}|{text}".encode("utf-8")).hexdigest()[:16]


def synth_vieneu(scenes: list[dict], voice_name: str, raw_dir: Path) -> None:
    import numpy as np
    import soundfile as sf
    from vieneu import Vieneu

    cache_file = raw_dir / "voice_cache.json"
    cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.is_file() else {}

    pending = []
    for sc in scenes:
        lid = sc["id"]
        txt = clean_for_vieneu(sc["speak"])
        h = line_hash("vieneu", voice_name, txt)
        wav_path = raw_dir / f"{lid}.wav"
        if wav_path.is_file() and wav_path.stat().st_size > 4000 and cache.get(lid) == h:
            print(f"  [CACHE] {lid} (VieNeu · {voice_name})", flush=True)
        else:
            pending.append((lid, txt, h, wav_path))

    if not pending:
        print("[Voice] All VieNeu lines up-to-date from cache.", flush=True)
        return

    t0 = time.time()
    print(f"[Voice] Loading VieNeu-TTS v3 Turbo ({voice_name}) for {len(pending)} line(s)...", flush=True)
    tts = Vieneu(mode="v3turbo")
    _ = tts.infer("Xin chào.", voice=voice_name)
    print(f"[Voice] VieNeu engine ready in {time.time() - t0:.1f}s.", flush=True)

    for lid, txt, h, wav_path in pending:
        ts = time.time()
        wave = np.asarray(tts.infer(txt, voice=voice_name), dtype=np.float32).reshape(-1)
        if not len(wave) or not np.isfinite(wave).all():
            raise RuntimeError(f"VieNeu generated invalid waveform for {lid}")
        sf.write(str(wav_path), wave, 48000, format="WAV", subtype="PCM_16")
        cache[lid] = h
        cache_file.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
        dur = len(wave) / 48000.0
        print(f"  [OK] {lid}: {dur:.2f}s (VieNeu 48kHz) in {time.time() - ts:.2f}s", flush=True)


async def _synth_edge_async(scenes: list[dict], edge_voice: str, raw_dir: Path) -> None:
    import edge_tts

    cache_file = raw_dir / "voice_cache.json"
    cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.is_file() else {}

    for idx, sc in enumerate(scenes):
        lid = sc["id"]
        txt = sc["speak"].strip()
        h = line_hash("edge", edge_voice, txt)
        wav_path = raw_dir / f"{lid}.wav"
        if wav_path.is_file() and wav_path.stat().st_size > 4000 and cache.get(lid) == h:
            print(f"  [CACHE] {lid} (edge-tts)", flush=True)
            continue

        if idx > 0:
            await asyncio.sleep(0.5)

        mp3_tmp = raw_dir / f"{lid}.tmp.mp3"
        last_err: Exception | None = None
        for attempt in range(1, 5):
            try:
                comm = edge_tts.Communicate(txt, edge_voice)
                await comm.save(str(mp3_tmp))
                last_err = None
                break
            except Exception as exc:
                last_err = exc
                if attempt < 4:
                    await asyncio.sleep(1.5 * attempt)
        if last_err is not None:
            raise last_err
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2",
                "-i", str(mp3_tmp), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(wav_path),
            ],
            check=True,
            **_popen_kwargs(),
        )
        mp3_tmp.unlink(missing_ok=True)
        cache[lid] = h
        cache_file.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  [OK] {lid} (edge-tts draft -> 48kHz WAV)", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate Vietnamese 48kHz voice lines for a video project")
    ap.add_argument("--project", required=True, help="Path to project directory containing project.json")
    ap.add_argument("--engine", choices=["auto", "vieneu", "edge"], default="auto", help="TTS engine override")
    ap.add_argument("--voice", default="", help="Override voice preset name (e.g. 'Hải Đăng', 'Mai Anh', 'Thiện Minh')")
    args = ap.parse_args()

    proj_dir = Path(args.project).resolve()
    spec = json.loads((proj_dir / "project.json").read_text(encoding="utf-8"))
    vcfg = spec.get("voice", {})

    engine = vcfg.get("engine", "vieneu") if args.engine == "auto" else args.engine
    raw_dir = proj_dir / "work" / "voice_raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    if engine == "vieneu":
        preset = args.voice or vcfg.get("preset", "Hải Đăng")
        synth_vieneu(spec["scenes"], preset, raw_dir)
    elif engine == "edge":
        edge_v = args.voice or vcfg.get("edge_fallback_voice", "vi-VN-NamMinhNeural")
        print("[Voice] Using edge-tts draft mode (use --engine vieneu for studio voice).", flush=True)
        asyncio.run(_synth_edge_async(spec["scenes"], edge_v, raw_dir))
    else:
        raise ValueError(f"Unsupported TTS engine: {engine}")


if __name__ == "__main__":
    main()
