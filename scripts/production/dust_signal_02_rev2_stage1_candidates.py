#!/usr/bin/env python3
"""DUST SIGNAL OST 02 — 'Orbital Vanguard' REVISION 02: Electronic RTS Identity Recovery (Stage 1 Candidates A, B, C).

Strict Revision 02 Rules:
  - Preserves rejected Rev1 untouched (ZERO context/tokens from Rev1 `ov02_s1_F`!).
  - Does NOT build a full song — generates ONLY 3 standalone 30-45s (`42.0s`) candidates for user selection:
      * Candidate A: Electronic keyboard lead + moving analog synth bass + punchy syncopated electronic drums (pure 90s sci-fi RTS)
      * Candidate B: Electronic keyboard lead + complex syncopated electronic beat + punchy synth brass (military call-and-response)
      * Candidate C: Electronic keyboard lead + electronic drums + synth bass + restrained French horn & low cello ostinato
  - All 3 must establish punchy electronic rhythm within the FIRST 5-10 SECONDS (`first10sDrumsRmsDb` audited!),
    keep electronic keyboards/synths on the MAIN MELODY, avoid violin/woodwind/fantasy-orchestra/world-music/generic-EDM drift,
    and remain 100% pure instrumental (`vocals < -45 dB`).
  - Uses short, positive-only prompts (zero `monumental space opera`, `sweeping violins`, `solo woodwinds`, `concert harp`, `concert hall`).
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
for d in (REV2_DIR, RAW_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

STYLE_A = (
    "Pure instrumental retro futuristic 1990s sci-fi real-time strategy game soundtrack, 122 bpm, D minor, "
    "keyboard-driven progressive electronic fusion, immediate punchy syncopated electronic drum kit with tight kick, crisp dry snare, and offbeat hi-hats, "
    "funky moving resonant analog synth bassline, prominent expressive 1990s Roland and Yamaha digital synthesizer lead playing an intricate memorable melody, "
    "crisp FM keyboard riffs, rhythmic digital plucks, metallic synth bells, urgent tactical groove with dynamic drum fills every 4 bars, "
    "compact punchy studio production, evolving instrumental composition"
)

STYLE_B = (
    "Pure instrumental retro futuristic 1990s sci-fi military real-time strategy game soundtrack, 123 bpm, D minor, "
    "keyboard-driven progressive electronic music, immediate complex syncopated electronic drums and industrial digital percussion, "
    "tight syncopated moving analog synth bass, prominent melodic 1990s digital synthesizer keyboard lead and rapid FM keyboard plucks "
    "trading sharp call-and-response phrases with powerful short synthetic brass stabs and bold synth-brass horn accents, "
    "urgent tactical military tension, intricate rhythmic interplay and evolving keyboard variations, compact studio production"
)

STYLE_C = (
    "Pure instrumental retro futuristic 1990s sci-fi real-time strategy game soundtrack, 122 bpm, D minor, "
    "keyboard-driven progressive electronic music, immediate punchy syncopated electronic drums, tight moving analog synth bass, "
    "prominent melodic digital synthesizer lead, intricate FM keyboard riffs, rhythmic digital plucks, metallic synth bells, "
    "powerful synthetic brass accents, urgent tactical groove, memorable electronic themes, intricate rhythmic interplay, "
    "dynamic military momentum, compact studio production, supporting low orchestral cello ostinato and heroic French horn accents, "
    "evolving instrumental composition"
)

# No [intro] tag -> forces punchy electronic drums & synth bass right inside the first 5-10 seconds!
LYRICS_IMMEDIATE_GROOVE = "[instrumental]\n\n[instrumental]\n"


def audit_rev2_candidate(wav_path: Path, rid: str, slot: str) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    peak_raw = float(np.max(np.abs(arr)))
    arr_n = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_n, sr)

    y22 = librosa.resample(arr_n[int(2.0 * sr) : int(min(dur - 1.0, 41.0) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    # Check onset density in first 10s vs 10..40s
    y_0_10 = librosa.resample(arr_n[: int(min(10.0, dur) * sr)].mean(axis=1), orig_sr=sr, target_sr=22050)
    onsets_0_10 = len(librosa.onset.onset_detect(y=y_0_10, sr=22050)) / min(10.0, dur)

    sep_dir = RAW_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu", "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    stems_full = {}
    stems_first10 = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg_full = sa[int(1.0 * ssr) : int(max(2.0, dur - 1.0) * ssr)]
        seg_10 = sa[int(1.0 * ssr) : int(min(10.0, dur) * ssr)]
        stems_full[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg_full ** 2) + 1e-12))), 2)
        stems_first10[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg_10 ** 2) + 1e-12))), 2)

    # Export clean 48k/24-bit normalized preview WAV + full 44.1k/192k audition MP3 (0:00..end!)
    norm_wav = RAW_DIR / f"{rid}_norm48k.wav"
    sf.write(str(norm_wav), arr_n.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    aud_mp3 = AUD_DIR / f"{rid}_full.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(norm_wav), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
        check=True,
    )

    return {
        "slot": slot,
        "runId": rid,
        "rawWavPath": str(wav_path),
        "normWavPath": str(norm_wav),
        "durationSec": round(dur, 3),
        "bpm": bpm,
        "first10sOnsetPerSec": round(onsets_0_10, 2),
        "audioIntegrity": ai["verdict"],
        "demucsFirst10sDb": stems_first10,
        "demucsFullDb": stems_full,
        "rhythmInFirst10s": bool(stems_first10["drums"] > -28.0),
        "zeroVocalClean": bool(stems_full["vocals"] < -45.0),
        "auditionClip": str(aud_mp3),
    }


def main() -> None:
    specs = [
        ("A", "ov02_rev2_A1_keys_bass_edrums_cfg170_s6101", STYLE_A, 1.70, 6101),
        ("B", "ov02_rev2_B1_keys_beat_synthbrass_cfg175_s6102", STYLE_B, 1.75, 6102),
        ("C", "ov02_rev2_C1_keys_edrums_horn_lowstr_cfg170_s6103", STYLE_C, 1.70, 6103),
    ]
    for slot, _, st, _, _ in specs:
        ph = validate_yue2_style_prompt(st)
        print(f"Prompt hygiene {slot}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for slot, rid, style, cfg, seed in specs:
        print(f"\n=== Generating Rev2 Stage 1 Candidate {slot} [{rid}] (dur=42s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=RAW_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_IMMEDIATE_GROOVE,
            abc="",
            cot="full",
            duration_sec=42.0,
            lm_seed=seed,
            seed=seed + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv="",
            timeout_sec=900,
        )
        rep = audit_rev2_candidate(Path(art.wav_path), rid, slot)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        rep["stylePrompt"] = style
        results.append(rep)
        print(
            f"  RESULT [{slot} / {rid}]: dur={rep['durationSec']}s | BPM={rep['bpm']} | "
            f"1st10sOnset={rep['first10sOnsetPerSec']}/s | 1st10sDrums={rep['demucsFirst10sDb']['drums']} dB | "
            f"fullStems={rep['demucsFullDb']} | AI={rep['audioIntegrity']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "rev2_stage1_round1_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
