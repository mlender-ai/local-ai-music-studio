#!/usr/bin/env python3
"""DUST SIGNAL OST 02 — 'Orbital Vanguard' REVISION 03: Dark Hollow Outer-Space Electronic RTS Rebuild.

User Rejection of Rev2 (Candidates A, B, C):
  - "아니 아예 다시만들라고 코드진행도 다시만들라고 어둡고 공허한 우주느낌이여야한다고 이상하다고 셋다"
  - Root Cause of Rev2 failure:
      1. Hand-written dense 16th-note ABC melodies (`ABC_A4`/`B3`/`C3`) with `Dm-Eb-A7` (`^c` harmonic minor) forced
         YuE2 into robotic MIDI-accordion/arcade/squeaky-sax phrasing and weird carnival cadences!
      2. Every user-loved track in this repo (`Frontier Command` ds01_s1_D, `Kieru Yume` s7101, `December Table`)
         used `abc=""` + `cot="full"` + moderate `cfg=1.45-1.55`, letting YuE2 compose organic, studio-grade
         chords, spacing, and timbre.
      3. Rev2 lacked DARK, COLD, HOLLOW, VAST EMPTY OUTER SPACE negative space & moody modal minor harmony!

Revision 03 Fresh-Start Design (ZERO Rev1/Rev2 context, ZERO hand-written melody ABC!):
  - `abc=""`, `cot="full"`, `cfg=1.48-1.55`, `duration_sec=60.0` (so YuE2 breathes naturally without rushing,
    then we ear-audit the full 60s and extract the cleanest 35-45s core audition window if needed).
  - Completely new dark cold modal minor keys (`C minor`, `E minor`, `D minor Dorian`) with ZERO bright pop/funk,
    ZERO harmonic-minor circus cadences, ZERO violins/flute/world-music, ZERO 4-on-the-floor club EDM:
      * Rev3_A: Cold hollow outer-space void + dark 1990s industrial electronic breakbeat + brooding sub-heavy analog
                synth bass + sparse echoing cold FM digital keyboard motifs & dark plucks (pure synths/keys/drums).
      * Rev3_B: Bleak dark space-station RTS groove + crisp mechanical electronic drums + deep pulsing synth bass +
                haunting cold digital keyboard lead answering slow ominous low synthetic brass swells in deep reverb.
      * Rev3_C: Dark lonely cosmic frontier electronic RTS groove + syncopated electronic drums + deep analog synth bass
                + echoing cold FM keyboards backed distantly by deep somber low French horns & dark low cello sustain.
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
for d in (REV3_DIR, RAW_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

STYLE_REV3_A = (
    "Pure instrumental dark atmospheric sci-fi strategy game soundtrack, 118 bpm, C minor, "
    "cold vast hollow outer space void and dark 1990s ambient industrial electronic breakbeat, "
    "deep cavernous sub-bass drone and echoing cold metallic FM digital synth bells ringing across dark empty space, "
    "locking tightly into a tense hypnotic syncopated electronic drum beat with crisp mechanical snare, distant echoing hi-hats, "
    "and deep brooding analog synth bassline, "
    "sparse haunting 1990s Roland digital synthesizer keyboard lead and dark glassy synth plucks with wide spacious reverb and empty negative space, "
    "bleak melancholic dark minor chord progression, cold lonely interstellar atmosphere, dark cinematic studio production"
)

STYLE_REV3_B = (
    "Pure instrumental dark futuristic 1990s sci-fi military strategy soundtrack, 120 bpm, E minor, "
    "cold bleak deep-space atmosphere fused with dark industrial electronic breakbeat and brooding analog synthesizers, "
    "deep resonant pulsing synth bass and crisp mechanical syncopated electronic drums with echoing metallic percussion, "
    "sparse haunting cold digital synthesizer keyboard melody and dark subtle arpeggiated synth pulse "
    "answering slow ominous low synthetic brass swells echoing through vast empty space, "
    "bleak dark minor harmony, tense tactical solitude in deep orbit, wide dark reverb and crisp studio production"
)

STYLE_REV3_C = (
    "Pure instrumental dark bleak deep-space sci-fi real-time strategy game soundtrack, 120 bpm, D minor Dorian, "
    "dark cold outer space emptiness with tight syncopated 1990s electronic breakbeat percussion, deep sub-heavy analog synth bass, "
    "and sparse echoing cold metallic Yamaha FM digital keyboard motifs with wide hollow reverb, "
    "slowly joined in the distance by deep somber low French horns and dark brooding low contrabass sustain "
    "anchoring the vast lonely scale of space, "
    "haunting minimal dark minor modal chord progression, tense cold futuristic military atmosphere, dark spacious studio mix"
)

LYRICS_DARK_SPACE = "[instrumental]\n\n[instrumental]\n"


def audit_take(wav_path: Path, rid: str, slot: str) -> dict:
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
    stems_full = {}
    drums_by_10s = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        stems_full[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(sa[int(2.0 * ssr) : int((dur - 1.0) * ssr)] ** 2) + 1e-12))), 2)
        if st == "drums":
            for t0 in range(0, int(dur), 10):
                t1 = min(int(dur), t0 + 10)
                if t1 - t0 >= 4:
                    drums_by_10s[f"{t0}_{t1}s"] = round(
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
        "slot": slot,
        "runId": rid,
        "rawWavPath": str(wav_path),
        "normWavPath": str(norm_wav),
        "durationSec": round(dur, 3),
        "bpm": bpm,
        "audioIntegrity": ai["verdict"],
        "drumsBy10sDb": drums_by_10s,
        "demucsFullDb": stems_full,
        "zeroVocalClean": bool(stems_full["vocals"] < -45.0),
        "auditionClip": str(aud_mp3),
    }


def main() -> None:
    specs = [
        ("A", "ov02_rev3_A1_void_space_keys_breakbeat_Cm_cfg150_s7101", STYLE_REV3_A, 1.50, 7101),
        ("B", "ov02_rev3_B1_bleak_space_synthbrass_Em_cfg155_s7102", STYLE_REV3_B, 1.55, 7102),
        ("C", "ov02_rev3_C1_dark_frontier_keys_horn_DmDor_cfg150_s7103", STYLE_REV3_C, 1.50, 7103),
    ]
    for slot, _, st, _, _ in specs:
        ph = validate_yue2_style_prompt(st)
        print(f"Prompt hygiene {slot}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for slot, rid, style, cfg, seed in specs:
        print(f"\n=== Generating Rev3 Dark Space RTS Candidate {slot} [{rid}] (dur=60s, abc='', cfg={cfg}, seed={seed}) ===", flush=True)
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
        rep = audit_take(Path(art.wav_path), rid, slot)
        rep["stopReason"] = str(art.stop_reason)
        rep["cfgScale"] = cfg
        rep["seed"] = seed
        rep["stylePrompt"] = style
        results.append(rep)
        print(
            f"  RESULT [{slot} / {rid}]: dur={rep['durationSec']}s | BPM={rep['bpm']} | "
            f"drums10s={rep['drumsBy10sDb']} | fullStems={rep['demucsFullDb']} | "
            f"AI={rep['audioIntegrity']} | zeroVoc={rep['zeroVocalClean']}",
            flush=True,
        )

    out_json = DATA_DIR / "rev3_dark_space_round1_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
