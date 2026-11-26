#!/usr/bin/env python3
"""
Step 2: Broadcast Audio Mastering & Word-Level Karaoke Timeline Builder.
- Applies Broadcast Vocal Chain EQ + Compressor to 48kHz VieNeu-TTS narration.
- Loads any MP3/WAV studio BGM via FFmpeg, performs equal-power intro->main crossfade,
  and carves ~10 dB smooth sidechain ducking under active speech.
- Synthesizes clean UI/cinema SFX (whoosh, flash, boom, pin, notify, pop, chime, spark, stamp, bell).
- Masters to EBU R128 (-14.5 LUFS, -1.0 dBTP) and exports work/timeline.json + work/master_audio.m4a.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np
from scipy.signal import butter, filtfilt

SR = 48000
BELOW_NORMAL = 0x00004000 if os.name == "nt" else 0


def _popen_kwargs() -> dict:
    return {"creationflags": BELOW_NORMAL} if os.name == "nt" else {}


def decode_to_wav_array(path: Path, stereo: bool = False) -> np.ndarray:
    """Decode any audio file (.wav, .mp3, .m4a, .ogg) into 48kHz float32 numpy array via FFmpeg."""
    ch = 2 if stereo else 1
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tmp_wav = Path(tf.name)
    try:
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2",
                "-i", str(path), "-ar", str(SR), "-ac", str(ch), "-c:a", "pcm_s16le", str(tmp_wav),
            ],
            check=True,
            **_popen_kwargs(),
        )
        with wave.open(str(tmp_wav), "rb") as wf:
            frames = wf.readframes(wf.getnframes())
            arr = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
            if stereo:
                arr = arr.reshape(-1, 2)
            return arr
    finally:
        tmp_wav.unlink(missing_ok=True)


def probe_wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wf:
        return round(wf.getnframes() / float(wf.getframerate() or SR), 3)


def lowpass(sig: np.ndarray, cutoff: float, order: int = 3) -> np.ndarray:
    b, a = butter(order, min(0.95, cutoff / (SR * 0.5)), btype="low")
    return filtfilt(b, a, sig).astype(np.float32)


def bandpass(sig: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    b, a = butter(order, [lo / (SR * 0.5), min(0.95, hi / (SR * 0.5))], btype="band")
    return filtfilt(b, a, sig).astype(np.float32)


def synth_sfx(kind: str) -> np.ndarray:
    rng = np.random.default_rng(109)
    if kind == "whoosh":
        dur = 0.44
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        noise = rng.normal(0, 1, len(t)).astype(np.float32)
        env = np.sin(np.pi * (t / dur)) ** 1.8
        w = lowpass(noise, 1450) - lowpass(noise, 180)
        sub = np.sin(2 * np.pi * (75 + 60 * np.sin(np.pi * t / dur)) * t) * 0.10
        return (0.28 * w * env + sub * env).astype(np.float32)
    if kind == "flash":
        dur = 0.50
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        noise = rng.normal(0, 1, len(t)).astype(np.float32)
        env = np.sin(np.pi * (t / dur)) ** 1.5
        air = bandpass(noise, 900, 4200) * env * 0.16
        shimmer = np.sin(2 * np.pi * (660 + 440 * (t / dur)) * t) * env * 0.10
        sub = np.sin(2 * np.pi * (95 * np.exp(-t * 8) + 46) * t) * np.exp(-t * 9) * 0.24
        return (air + shimmer + sub).astype(np.float32)
    if kind == "boom":
        dur = 1.10
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        freq = 36 + 58 * np.exp(-t * 7.5)
        sub = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 2.8)
        hit = lowpass(rng.normal(0, 1, len(t)).astype(np.float32), 340) * np.exp(-t * 22)
        return (0.40 * sub + 0.16 * hit).astype(np.float32)
    if kind == "pin":
        dur = 0.55
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        drop_f = 480 * np.exp(-t * 14) + 110
        drop = np.sin(2 * np.pi * np.cumsum(drop_f) / SR) * np.exp(-t * 11) * (t < 0.15)
        t2 = np.maximum(0, t - 0.10)
        ping = (np.sin(2 * np.pi * 1046.5 * t2) * np.exp(-t2 * 9) + 0.4 * np.sin(2 * np.pi * 1568 * t2) * np.exp(-t2 * 12)) * (t >= 0.10)
        return (0.28 * drop + 0.22 * ping).astype(np.float32)
    if kind == "notify":
        t = np.linspace(0, 0.36, int(SR * 0.36), endpoint=False)
        n1 = np.sin(2 * np.pi * 784 * t) * np.exp(-t * 15) * (t < 0.12)
        t2 = np.maximum(0, t - 0.09)
        n2 = np.sin(2 * np.pi * 1175 * t2) * np.exp(-t2 * 11) * (t >= 0.09)
        return (0.20 * (n1 + n2)).astype(np.float32)
    if kind == "pop":
        t = np.linspace(0, 0.14, int(SR * 0.14), endpoint=False)
        f = 340 + 580 * np.exp(-t * 30)
        return (0.30 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 28)).astype(np.float32)
    if kind == "chime":
        dur = 0.85
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        out = np.zeros_like(t)
        for off, freq in [(0.0, 523.25), (0.08, 659.25), (0.16, 783.99)]:
            lt = np.maximum(0, t - off)
            out += (t >= off) * np.sin(2 * np.pi * freq * lt) * np.exp(-lt * 5.2)
        return (0.16 * out).astype(np.float32)
    if kind == "spark":
        dur = 0.40
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        sh = bandpass(rng.normal(0, 1, len(t)).astype(np.float32), 2200, 6800) * np.exp(-t * 14)
        tone = np.sin(2 * np.pi * 1318.5 * t) * np.exp(-t * 10)
        return (0.13 * sh + 0.10 * tone).astype(np.float32)
    if kind == "stamp":
        dur = 0.36
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        thump = np.sin(2 * np.pi * (115 * np.exp(-t * 10) + 42) * t) * np.exp(-t * 14)
        snap = bandpass(rng.normal(0, 1, len(t)).astype(np.float32), 620, 2600) * np.exp(-t * 38)
        return (0.36 * thump + 0.16 * snap).astype(np.float32)
    if kind == "bell":
        dur = 1.35
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        b = np.sin(2 * np.pi * 880 * t) * np.exp(-t * 3.2) + 0.35 * np.sin(2 * np.pi * 1760 * t) * np.exp(-t * 4.8)
        return (0.17 * b).astype(np.float32)
    return np.zeros(1, dtype=np.float32)


def load_looped_bgm(bgm_path: Path, total_dur: float) -> np.ndarray:
    n = int(math.ceil(total_dur * SR))
    clip = decode_to_wav_array(bgm_path, stereo=True)
    trim = min(int(SR * 0.30), len(clip) // 8)
    if len(clip) > trim * 3:
        clip = clip[trim:-trim]

    xfade = min(int(SR * 2.2), len(clip) // 4)
    step = max(SR, len(clip) - xfade)
    out = np.zeros((n, 2), dtype=np.float32)
    pos = 0
    while pos < n:
        end = min(n, pos + len(clip))
        seg_len = end - pos
        chunk = clip[:seg_len].copy()
        if pos > 0:
            fi = min(xfade, seg_len)
            chunk[:fi] *= np.sin(np.linspace(0, math.pi * 0.5, fi, dtype=np.float32))[:, None]
        if pos + len(clip) < n:
            fo = min(xfade, seg_len)
            chunk[-fo:] *= np.cos(np.linspace(0, math.pi * 0.5, fo, dtype=np.float32))[:, None]
        out[pos:end] += chunk
        pos += step

    rms = float(np.sqrt(np.mean(out ** 2))) + 1e-6
    return out * (0.155 / rms)


def split_karaoke_chunks(sub_tagged: str, start_sec: float, end_sec: float, max_words: int = 4) -> list[dict[str, Any]]:
    raw_tokens: list[dict[str, Any]] = []
    re_tag = re.compile(r"\{([a-z_]+):([^}]+)\}")
    pos = 0
    for m in re_tag.finditer(sub_tagged):
        if m.start() > pos:
            for w in sub_tagged[pos:m.start()].split():
                raw_tokens.append({"w": w, "color": None})
        col = m.group(1)
        for w in m.group(2).split():
            raw_tokens.append({"w": w, "color": col})
        pos = m.end()
    if pos < len(sub_tagged):
        for w in sub_tagged[pos:].split():
            raw_tokens.append({"w": w, "color": None})

    tokens: list[dict[str, Any]] = []
    for tok in raw_tokens:
        w = tok["w"]
        if re.fullmatch(r"[,.;:!?—·]+", w):
            if tokens:
                tokens[-1]["w"] += (" " + w if w in ("—", "·") else w)
            continue
        tokens.append(tok)

    if not tokens:
        return []

    groups: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []
    for tok in tokens:
        cur.append(tok)
        ends_punct = bool(re.search(r"[,.;:!?—·]$", tok["w"]))
        if len(cur) >= max_words or (ends_punct and len(cur) >= 2):
            groups.append(cur)
            cur = []
    if cur:
        if len(cur) == 1 and groups:
            groups[-1].extend(cur)
        else:
            groups.append(cur)

    total_chars = max(1, sum(sum(max(2, len(t["w"])) for t in g) for g in groups))
    dur = max(0.25, end_sec - start_sec)
    cursor = start_sec
    chunks: list[dict[str, Any]] = []
    for g in groups:
        g_chars = max(1, sum(max(2, len(t["w"])) for t in g))
        g_dur = dur * (g_chars / total_chars)
        w_cursor = cursor
        timed_words = []
        for t in g:
            wc = max(2, len(t["w"]))
            wd = g_dur * (wc / g_chars)
            timed_words.append({
                "w": t["w"],
                "color": t["color"],
                "start": round(w_cursor, 3),
                "end": round(w_cursor + wd, 3),
            })
            w_cursor += wd
        chunks.append({
            "start": round(cursor, 3),
            "end": round(min(end_sec, cursor + g_dur), 3),
            "words": timed_words,
        })
        cursor += g_dur
    if chunks:
        chunks[-1]["end"] = round(end_sec, 3)
        chunks[-1]["words"][-1]["end"] = round(end_sec, 3)
    return chunks


def resolve_asset(proj_dir: Path, rel_or_abs: str) -> Path:
    p = Path(rel_or_abs)
    return p if p.is_absolute() else (proj_dir / p).resolve()


def main() -> None:
    ap = argparse.ArgumentParser(description="Master Broadcast Vocal + MusicGen BGM + Karaoke timeline")
    ap.add_argument("--project", required=True, help="Path to project directory containing project.json")
    ap.add_argument("--fps", type=int, default=0, help="Override FPS (default from project.json or 60)")
    args = ap.parse_args()

    proj_dir = Path(args.project).resolve()
    spec = json.loads((proj_dir / "project.json").read_text(encoding="utf-8"))
    fps = args.fps or int(spec.get("fps", 60))
    speed = float(spec.get("voice", {}).get("speed", 1.06))
    acfg = spec.get("audio", {})

    work_dir = proj_dir / "work"
    raw_dir = work_dir / "voice_raw"
    clean_dir = work_dir / "voice_clean"
    clean_dir.mkdir(parents=True, exist_ok=True)

    scenes_out = []
    chunks_out = []
    cur_t = 0.25

    for idx, sc in enumerate(spec["scenes"]):
        s_start = 0.0 if idx == 0 else round(cur_t, 3)
        lid = sc["id"]
        raw_wav = raw_dir / f"{lid}.wav"
        clean_wav = clean_dir / f"{lid}.wav"
        if not raw_wav.is_file():
            raise FileNotFoundError(f"Missing voice WAV: {raw_wav}. Run gen_voice.py first.")

        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2",
                "-i", str(raw_wav),
                "-af", f"silenceremove=start_periods=1:start_threshold=-42dB:stop_periods=-1:stop_duration=0.16:stop_threshold=-42dB,atempo={speed:.3f}",
                "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le",
                str(clean_wav),
            ],
            check=True,
            **_popen_kwargs(),
        )
        dur = probe_wav_duration(clean_wav)
        l_start = round(cur_t, 3)
        l_end = round(cur_t + dur, 3)
        chunks_out.extend(split_karaoke_chunks(sc["sub"], l_start, l_end, max_words=4))

        cur_t += dur + float(sc.get("pause_after", 0.25))
        s_end = round(cur_t, 3)

        sc_entry = dict(sc)
        sc_entry.update({
            "start": s_start,
            "end": s_end,
            "duration": round(s_end - s_start, 3),
            "line_start": l_start,
            "line_end": l_end,
            "line_dur": dur,
            "wav": str(clean_wav),
            "image_url": "file:///" + str(resolve_asset(proj_dir, sc["image"])).replace("\\", "/"),
        })
        if sc.get("image_b"):
            sc_entry["image_b_url"] = "file:///" + str(resolve_asset(proj_dir, sc["image_b"])).replace("\\", "/")
        if sc.get("qr_image"):
            sc_entry["qr_url"] = "file:///" + str(resolve_asset(proj_dir, sc["qr_image"])).replace("\\", "/")
        scenes_out.append(sc_entry)

    total_dur = round(cur_t, 3)
    total_frames = int(round(total_dur * fps))
    n = int(math.ceil(total_dur * SR))

    voice_raw = np.zeros(n, dtype=np.float32)
    sfx_track = np.zeros(n, dtype=np.float32)

    for sc in scenes_out:
        w = decode_to_wav_array(Path(sc["wav"]), stereo=False)
        i0 = int(round(sc["line_start"] * SR))
        i1 = min(n, i0 + len(w))
        if i1 > i0:
            voice_raw[i0:i1] += w[: i1 - i0]

        if sc.get("sfx"):
            s = synth_sfx(sc["sfx"])
            off = sc["line_end"] - 0.16 if sc["sfx"] in ("bell", "chime", "stamp", "spark") else sc["line_start"] + 0.14
            si0 = max(0, int(round(off * SR)))
            si1 = min(n, si0 + len(s))
            if si1 > si0:
                sfx_track[si0:si1] += s[: si1 - si0]

        if sc.get("sfx_in") and sc["start"] > 0.15:
            s = synth_sfx(sc["sfx_in"])
            si0 = max(0, int(round((sc["start"] - 0.14) * SR)))
            si1 = min(n, si0 + len(s))
            if si1 > si0:
                sfx_track[si0:si1] += s[: si1 - si0]

    # Broadcast Vocal Chain (warm presence EQ + smooth compressor)
    v_in = work_dir / "_voice_in.wav"
    v_pro = work_dir / "_voice_pro.wav"
    with wave.open(str(v_in), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(voice_raw * 32767.0, -32768, 32767).astype(np.int16).tobytes())

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2",
            "-i", str(v_in),
            "-af",
            "highpass=f=75,equalizer=f=190:t=q:w=1.2:g=1.8,equalizer=f=3200:t=q:w=1.3:g=2.6,"
            "equalizer=f=9500:t=q:w=1.5:g=1.3,acompressor=threshold=-19dB:ratio=2.5:attack=10:release=135:makeup=2.4",
            "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le",
            str(v_pro),
        ],
        check=True,
        **_popen_kwargs(),
    )
    voice_track = decode_to_wav_array(v_pro, stereo=False)
    voice_track = np.pad(voice_track, (0, max(0, n - len(voice_track))))[:n]
    v_in.unlink(missing_ok=True)
    v_pro.unlink(missing_ok=True)

    # Studio BGM mixing (dual crossfade or single track)
    t_arr = np.arange(n, dtype=np.float32) / SR
    bgm_intro_rel = acfg.get("bgm_intro")
    bgm_main_rel = acfg.get("bgm_main")
    if bgm_intro_rel and bgm_main_rel:
        b1 = load_looped_bgm(resolve_asset(proj_dir, bgm_intro_rel), total_dur)
        b2 = load_looped_bgm(resolve_asset(proj_dir, bgm_main_rel), total_dur)
        sw_idx = min(len(scenes_out) - 1, int(acfg.get("bgm_switch_scene", 2)))
        pivot_t = scenes_out[sw_idx]["start"]
        blend = np.clip((t_arr - (pivot_t - 1.0)) / 2.0, 0.0, 1.0)
        bgm = b1 * np.cos(blend * math.pi * 0.5)[:, None] + b2 * np.sin(blend * math.pi * 0.5)[:, None]
    elif bgm_main_rel or bgm_intro_rel:
        bgm = load_looped_bgm(resolve_asset(proj_dir, bgm_main_rel or bgm_intro_rel), total_dur)
    else:
        bgm = np.zeros((n, 2), dtype=np.float32)

    env_fade = np.minimum(1.0, t_arr / 0.5) * np.minimum(1.0, np.maximum(0.0, (total_dur - t_arr) / 1.6))
    bgm *= env_fade[:, None]

    # Voice-activity sidechain ducking (~10 dB under narration)
    abs_v = np.abs(voice_track)
    win = int(SR * 0.24)
    csum = np.cumsum(np.pad(abs_v, (win // 2, win - win // 2), mode="edge"))
    env_v = (csum[win:] - csum[:-win]) / win
    speech_active = np.clip(env_v / 0.026, 0.0, 1.0)
    bgm_ducked = bgm * (1.0 - 0.68 * speech_active)[:, None]

    mix_l = voice_track * 0.96 + bgm_ducked[:, 0] * 0.76 + sfx_track * 0.52
    mix_r = voice_track * 0.96 + bgm_ducked[:, 1] * 0.76 + sfx_track * 0.52
    mix = np.stack([mix_l, mix_r], axis=1)
    peak = float(np.max(np.abs(mix))) + 1e-9
    if peak > 0.92:
        mix *= 0.92 / peak

    raw_mix = work_dir / "_mix_raw.wav"
    with wave.open(str(raw_mix), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(mix * 32767.0, -32768, 32767).astype(np.int16).tobytes())

    target_lufs = float(acfg.get("target_lufs", -14.5))
    master_wav = work_dir / "_master.wav"
    master_m4a = work_dir / "master_audio.m4a"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2",
            "-i", str(raw_mix),
            "-af", f"highpass=f=40,loudnorm=I={target_lufs}:TP=-1.0:LRA=6",
            "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
            str(master_wav),
        ],
        check=True,
        **_popen_kwargs(),
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2",
            "-i", str(master_wav), "-c:a", "aac", "-b:a", "192k", str(master_m4a),
        ],
        check=True,
        **_popen_kwargs(),
    )
    raw_mix.unlink(missing_ok=True)
    master_wav.unlink(missing_ok=True)

    energy = []
    step_s = max(1, int(SR / fps))
    for fi in range(total_frames):
        s0 = fi * step_s
        s1 = min(n, s0 + step_s)
        e = float(np.sqrt(np.mean(voice_track[s0:s1] ** 2))) if s1 > s0 else 0.0
        energy.append(round(min(1.0, e * 6.5), 3))

    timeline = {
        "name": spec.get("name", proj_dir.name),
        "brand": spec.get("brand", "PROMO STUDIO"),
        "top_badge": spec.get("top_badge", ""),
        "fps": fps,
        "total_duration": total_dur,
        "total_frames": total_frames,
        "scenes": scenes_out,
        "captions": chunks_out,
        "energy": energy,
    }
    tl_path = work_dir / "timeline.json"
    tl_path.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[Audio OK] {total_dur:.2f}s ({total_frames} frames @ {fps}fps) | {len(chunks_out)} karaoke chunks | {master_m4a.stat().st_size//1024} KB", flush=True)


if __name__ == "__main__":
    main()
