#!/usr/bin/env python3
"""DUST SIGNAL OST 02 — 'Orbital Vanguard' REVISION 03 — Dark Hollow Space Candidate B Fix (B2 / B3).

Audit of Rev3 Round 1:
  - Rev3_A1 (`C minor`, `vocals=-86.1 dB`): PASS — Bone-chilling cold hollow outer space void (`0:00-0:17`) ->
    echoing cold metallic FM digital keyboard arpeggio (`0:17-0:35`) -> dark pulsing analog synth bass & electronic groove (`0:35-1:00`).
  - Rev3_C1 (`D minor Dorian`, `vocals=-71.3 dB`): PASS — Deep hollow sub-bass space void (`0:00-0:08`) ->
    dark resonant pulsing sci-fi synth bass (`0:08-0:24`) -> tight dark electronic beat (`0:24-0:40`) ->
    haunting lonely dark outer-space synthesizer melody (`0:40-1:00`).
  - Rev3_B1 (`E minor`): REJECTED — 0:04-0:19 opened with an Armenian/Middle-Eastern ethnic reed wind triggered by
    "solitude / bleak swell".

Targeted Fix for Candidate B (`B2`, `B3`, `abc=""`, `cot="full"`, `cfg=1.50-1.55`, `dur=60s`):
  - Keep 100% pure cold dark hollow outer-space electronic RTS aesthetic (ZERO ethnic/reed/flute/violin words).
  - Emphasize syncopated 1990s industrial breakbeat drums (crisp dry mechanical snare, syncopated kick — NOT 4-on-the-floor
    club techno) + dark moving analog synth bass + cold echoing 90s digital synthesizer keyboard lead + deep ominous
    dark synth-brass & distant low French horn chords across empty dark outer space!
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import (
    run_yue2_native_generation,
    scan_audio_integrity,
    validate_yue2_style_prompt,
)

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_02_Orbital_Vanguard"
REV3_DIR = OUT_ROOT / "Rev3_DarkSpace_Candidates"
RAW_DIR = REV3_DIR / "raw_takes"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_rev3_s1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"

STYLE_REV3_B2 = (
    "Pure instrumental dark atmospheric 1990s sci-fi real-time strategy game soundtrack, 120 bpm, E minor, "
    "cold vast hollow outer space emptiness fused with dark industrial breakbeat drums and brooding analog synthesizers, "
    "opening with deep dark analog sub-bass pad and cold echoing metallic digital synth pings across empty space, "
    "building quickly into a tense syncopated 1990s breakbeat electronic drum groove with crisp mechanical backbeat snare, "
    "tight syncopated kick, metallic hi-hats, and gritty pulsing analog synth bass, "
    "prominent cold expressive 1990s digital synthesizer keyboard lead and dark FM plucks trading stark minimal phrases "
    "with deep ominous synthetic brass chords and heavy low brass hits echoing through dark empty space, "
    "dark minimal minor modal progression, cold futuristic space warfare mood, spacious dark studio production"
)

STYLE_REV3_B3 = (
    "Pure instrumental dark hollow deep-space sci-fi strategy soundtrack, 122 bpm, F minor, "
    "vast cold interstellar void and dark 1990s sci-fi workstation electronica with syncopated military breakbeat percussion, "
    "deep cavernous analog synthesizer drone, resonant dark moving synth bassline, and punchy dry syncopated electronic drums "
    "with crisp snare and mechanical percussion fills, "
    "haunting sparse cold metallic Yamaha FM keyboard melody and subtle dark arpeggiated digital plucks "
    "accompanied by deep brooding low synth-brass swells and dark distant French horn chords across empty outer space, "
    "cold melancholic dark minor chords with wide negative space, dark cinematic studio mix"
)

LYRICS_DARK_SPACE = "[instrumental]\n\n[instrumental]\n"


def audit_take(wav_path: Path, rid: str) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr_n[int(6.0 * sr) : int(min(dur - 2.0, 58.0) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    sep_dir = RAW_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    stems_full, drums_10 = {}, {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        stems_full[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(sa[int(2.0 * ssr) : int((dur - 1.0) * ssr)] ** 2) + 1e-12))), 2)
        if st == "drums":
            for t0 in range(0, int(dur), 10):
                t1 = min(int(dur), t0 + 10)
                if t1 - t0 >= 4:
                    drums_10[f"{t0}_{t1}s"] = round(
                        20.0 * np.log10(float(np.sqrt(np.mean(sa[t0 * ssr : t1 * ssr] ** 2) + 1e-12))), 2
                    )

    norm_wav = RAW_DIR / f"{rid}_norm48k.wav"
    sf.write(str(norm_wav), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    aud_mp3 = AUD_DIR / f"{rid}_full60s.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(norm_wav), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
        check=True,
    )
    return {
        "slot": "B",
        "runId": rid,
        "rawWavPath": str(wav_path),
        "normWavPath": str(norm_wav),
        "durationSec": round(dur, 3),
        "bpm": bpm,
        "audioIntegrity": ai["verdict"],
        "drumsBy10sDb": drums_10,
        "demucsFullDb": stems_full,
        "zeroVocalClean": bool(stems_full["vocals"] < -45.0),
        "auditionClip": str(aud_mp3),
    }


def main() -> None:
    specs = [
        ("ov02_rev3_B2_dark_space_breakbeat_brass_Em_cfg150_s7201", STYLE_REV3_B2, 1.50, 7201),
        ("ov02_rev3_B3_hollow_space_breakbeat_horn_Fm_cfg155_s7202", STYLE_REV3_B3, 1.55, 7202),
    ]
    for rid, st, _, _ in specs:
        ph = validate_yue2_style_prompt(st)
        print(f"Prompt hygiene {rid}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for rid, style, cfg, seed in specs:
        print(f"\n=== Generating Rev3 Dark Space Candidate B [{rid}] (dur=60s, abc='', cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=RAW_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_DARK_SPACE,
            abc="",
            cot="full",
            duration_sec=60.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv="",
            timeout_sec=900,
        )
        rep = audit_take(Path(art.wav_path), rid)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        rep["stylePrompt"] = style
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s | BPM={rep['bpm']} | "
            f"drums10s={rep['drumsBy10sDb']} | fullStems={rep['demucsFullDb']} | "
            f"AI={rep['audioIntegrity']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "rev3_dark_space_round2_B_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
