#!/usr/bin/env python3
"""DUST SIGNAL OST 02 — 'Orbital Vanguard' REVISION 02 — Targeted Candidate A Fix (Dark Beat-1 Electronic RTS Keys + Bass + Drums).

Why A4 is needed:
  - B3 (`ov02_rev2_B3`) and C3 (`ov02_rev2_C3`) both PASSED direct ear audit with flying colors (exact 123.05 BPM, dark 90s sci-fi RTS
    identity, immediate electronic groove, prominent 90s keyboard leads, zero violin/fantasy/EDM/vocals).
  - A3 (`ov02_rev2_A3`) had awesome dark retro-futuristic keyboards & synth bass, but delayed drums until 0:30 (`1st10sDrums = -83.15 dB`),
    failing Section 08's strict 'rhythm in first 10s' gate.
  - A2 (`ov02_rev2_A2`) had great immediate breakbeat drums (`-25.0 dB`) and keyboard lead, but slightly bright jazz-funk harmony.
  - Fix for A4/A4b: Apply C3's proven beat-1 syncopated breakbeat drum & tight moving analog synth bass recipe with dark D-minor
    tactical harmony (ZERO orchestra/horns/strings, ZERO bright jazz-funk), delivering pure 90s sci-fi RTS Electronic Keyboard Lead +
    Synth Bass + Electronic Drums right from 0:00!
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
REV2_DIR = OUT_ROOT / "Rev2_Stage1_Candidates"
RAW_DIR = REV2_DIR / "raw_takes"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_02_rev2_s1"
)
DATA_DIR = REPO_ROOT / "docs/production-tests/dust_signal_02_data"

STYLE_A4 = (
    "Pure instrumental dark retro futuristic 1990s sci-fi real-time strategy game soundtrack, 122 bpm, D minor, "
    "90s electronic breakbeat and keyboard-driven digital synthesizer fusion, "
    "starting immediately on beat one with tight punchy syncopated electronic breakbeat drums, crisp dry backbeat snare, "
    "offbeat hi-hats, complex electronic percussion, and crisp drum fills every four bars, "
    "tight pulsing moving resonant analog synth bassline interlocked with the electronic kick, "
    "prominent sharp 1990s Roland and Yamaha FM digital synthesizer keyboard lead playing a dark memorable sci-fi theme, "
    "intricate metallic FM keyboard riffs, resonant digital plucks, and sparkling metallic synth bells trading rhythmic counter-melodies, "
    "urgent tactical military space command groove, compact dry 1990s studio production"
)

# Proven beat-1 rhythmic density & dark D-minor tactical harmony (Dm - Eb - Gm - Bb - A7, zero cheerful C/F/G pop lift)
ABC_A4 = """X:1
T:Orbital Vanguard Rev2 A4 Dark Keys Bass Drums
M:4/4
L:1/16
Q:1/4=122
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Dm
% instrumental
V: Vocal
"Dm"z16|"Dm"z16|"Eb"z16|"A7"z16|
V: Ins
d3f3a2 z2_b2a2f2|A2d2_e2z2 d2A2F2D2|_e3g3_b2 z2a2g2_e2|a3g3e2 ^c2z2A4|
V: Vocal
"Dm"z16|"Gm"z16|"Bb"z16|"A7"z16|
V: Ins
d3_e3f2 z2d2A2F2|g3_b3d'2 z2c'2_b2g2|_b3a3f2 z2d2_B2F2|a3g3e2 ^c2e2a2z2|
V: Vocal
"Dm"z16|"Eb"z16|"Gm"z16|"Dm"z16|
V: Ins
a2z2d'2c'2 _b2a2f2z2|_b2z2_e'2d'2 _b2g2_e2z2|g3a3_b2 d'2_b2a2g2|a3f3d2 A2d2f2z2|
V: Vocal
"Bb"z16|"Gm"z16|"Eb"z16|"A7"z16|
V: Ins
f2_b2d'2z2 _b2f2d2_B2|g2_b2d'2z2 c'2_b2g2d2|_e2g2_b2z2 g2_e2_B2G2|a4e4 ^c4z4|
V: Vocal
"Dm"z16|"Eb"z16|"Gm"z16|"A7"z16|
V: Ins
d'3_e'3d'2 z2a2f2d2|_e'3d'3_b2 z2g2_e2_B2|g3_b3d'2 z2c'2_b2g2|a3^c'3e'2 a4z4|
V: Vocal
"Dm"z16|"Bb"z16|"Eb"z16|"Dm"z16|
V: Ins
d'2z2a3f d2z2A2F2|_b2z2f3d _B2z2F2z2|_e'2z2_b3g _e2z2_B2z2|d'8 z8|
"""


def audit(wav_path: Path, rid: str) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr_n[int(2.0 * sr) : int(min(dur - 1.0, 41.0) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    y_0_10 = librosa.resample(arr_n[: int(min(10.0, dur) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    onsets_0_10 = len(librosa.onset.onset_detect(y=y_0_10, sr=22050)) / min(10.0, dur)

    sep_dir = RAW_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    stems_full, stems_10 = {}, {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        stems_full[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(sa[int(1.0 * ssr) : int(max(2.0, dur - 1.0) * ssr)] ** 2) + 1e-12))), 2)
        stems_10[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(sa[int(1.0 * ssr) : int(min(10.0, dur) * ssr)] ** 2) + 1e-12))), 2)

    norm_wav = RAW_DIR / f"{rid}_norm48k.wav"
    sf.write(str(norm_wav), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    aud_mp3 = AUD_DIR / f"{rid}_full.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(norm_wav), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
        check=True,
    )
    return {
        "slot": "A",
        "runId": rid,
        "rawWavPath": str(wav_path),
        "normWavPath": str(norm_wav),
        "durationSec": round(dur, 3),
        "bpm": bpm,
        "first10sOnsetPerSec": round(onsets_0_10, 2),
        "audioIntegrity": ai["verdict"],
        "demucsFirst10sDb": stems_10,
        "demucsFullDb": stems_full,
        "rhythmInFirst10s": bool(stems_10["drums"] > -28.0),
        "zeroVocalClean": bool(stems_full["vocals"] < -45.0),
        "auditionClip": str(aud_mp3),
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_A4)
    print(f"Prompt hygiene A4: {ph}", flush=True)
    assert ph["safeForYue2"], ph

    results = []
    for rid, cfg, seed in [
        ("ov02_rev2_A4_dark_beat1_keys_bass_drums_cfg170_s6401", 1.70, 6401),
        ("ov02_rev2_A4b_dark_beat1_keys_bass_drums_cfg175_s6402", 1.75, 6402),
    ]:
        print(f"\n=== Generating Rev2 Candidate A Fix [{rid}] (dur=42s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=RAW_DIR,
            run_id=rid,
            style=STYLE_A4,
            lyrics="[instrumental]\n",
            abc=ABC_A4,
            cot="full",
            duration_sec=42.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv="",
            timeout_sec=900,
        )
        rep = audit(Path(art.wav_path), rid)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        rep["stylePrompt"] = STYLE_A4
        results.append(rep)
        print(
            f"  RESULT [{rid}]: dur={rep['durationSec']}s | BPM={rep['bpm']} | "
            f"1st10sOnset={rep['first10sOnsetPerSec']}/s | 1st10sDrums={rep['demucsFirst10sDb']['drums']} dB | "
            f"fullStems={rep['demucsFullDb']} | AI={rep['audioIntegrity']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "rev2_stage1_round3_A_fix.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
