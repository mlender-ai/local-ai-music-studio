#!/usr/bin/env python3
"""DUST SIGNAL OST 02 — 'Orbital Vanguard' REVISION 02 — Round 2 (Root-Cause Fix for Electronic RTS Identity).

Root-Cause Diagnosis from Round 1 (`A1`, `B1`, `C1`):
  1. `cot="full"` with `abc=""` caused YuE2 to self-generate 24-32 bar `% intro` sections (`A1` 189 lines, `C1` 158 lines),
     leaving the first 32 seconds drumless (`1st10sDrums = -74.7 dB` / `-80.2 dB`).
  2. Phrase `"progressive electronic music"` at `122-123 BPM` triggered 4-on-the-floor Progressive House/Trance in `B1` at `0:23`.
  3. `"low orchestral cello"` paired with a sustained `D16-` self-generated intro caused `C1` to open with 8s solo violin.

Targeted Engineering Fix for Round 2 (`A2`, `B2`, `C2` — completing 6-take Phase 08 budget):
  1. Supply short, punchy, syncopated 24-bar rhythmic ABC scores starting IMMEDIATELY at Bar 1 (`% instrumental`, ZERO `% intro`!),
     using real rests (`z`), dotted-8th syncopation, and modal chord changes (`Dm-C-Bb-A7 / Gm-F-Eb-A7`) — NO scalar runs!
  2. Replace `"progressive electronic"` with authentic 1990s non-EDM electronic RTS & synth-fusion genre anchors:
     `1990s breakbeat synth-funk`, `retro 90s PC sci-fi strategy game fusion`, `industrial breakbeat drum machine with crisp
     backbeat snare on 2 and 4 and syncopated kick`, `bouncy moving resonant analog synth bass`, `prominent 90s Yamaha DX7 and
     Roland digital synthesizer keyboard lead`, `punchy 90s synth-brass stabs` — 0% 4-on-the-floor EDM, 0% violin/flute/world-music!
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

# Candidate A2: Pure 90s Sci-Fi RTS Electronic Keyboard Lead + Funky Synth Bass + Syncopated Breakbeat Drums
STYLE_A2 = (
    "Pure instrumental retro 1990s sci-fi real-time strategy game soundtrack, 122 bpm, D minor, "
    "90s breakbeat synth-funk and keyboard-driven electronic jazz-rock fusion, "
    "starting immediately on beat one with punchy dry breakbeat drum machine, syncopated kick, crisp backbeat snare on two and four, "
    "offbeat hi-hats, and tight electronic drum fills every four bars, "
    "bouncy funky moving resonant analog synth bassline locked to the drums, "
    "prominent expressive 1990s Roland and Yamaha FM digital synthesizer keyboard lead playing an intricate syncopated sci-fi melody, "
    "crisp FM keyboard riffs, resonant clav-like digital plucks, and bright metallic synth bells, "
    "urgent tactical RTS groove, compact dry 1990s studio production"
)

# Candidate B2: Electronic Keyboard Lead + Complex Syncopated Breakbeat + Bold Synth Brass Call-and-Response
STYLE_B2 = (
    "Pure instrumental retro 1990s sci-fi military real-time strategy game soundtrack, 123 bpm, D minor, "
    "90s industrial breakbeat and synth-brass keyboard fusion, "
    "starting immediately on beat one with complex syncopated electronic breakbeat drums, punchy dry snare, metallic digital percussion, "
    "and tight syncopated analog synth bass, "
    "prominent melodic 1990s digital synthesizer keyboard lead and crisp rhythmic FM keyboard plucks "
    "trading sharp call-and-response phrases with punchy staccato 1990s synthetic brass stabs and bold synth-brass horn riffs, "
    "urgent military command tension, dynamic keyboard variations and drum fills, compact punchy studio production"
)

# Candidate C2: Electronic Keyboard Lead + Breakbeat Drums + Synth Bass + Restrained French Horn & Low Cello Pulse
STYLE_C2 = (
    "Pure instrumental retro 1990s sci-fi real-time strategy game soundtrack, 122 bpm, D minor, "
    "90s breakbeat synth-fusion with restrained cinematic brass backing, "
    "starting immediately on beat one with tight syncopated breakbeat electronic drums, crisp dry backbeat snare, offbeat hi-hats, "
    "and funky moving resonant analog synth bass, "
    "prominent expressive 1990s digital synthesizer keyboard lead, intricate FM keyboard riffs, rhythmic digital plucks, and metallic synth bells "
    "carrying the main melody throughout, "
    "supported cleanly in the background by short heroic French horn accents, punchy synth brass hits, and tight low staccato bass strings "
    "for subtle military scale, compact studio production"
)

# Short, punchy, syncopated 24-bar RTS ABC (ZERO % intro -> full drums & synth groove on Bar 1!)
ABC_A2 = """X:1
T:Orbital Vanguard Rev2 A
M:4/4
L:1/16
Q:1/4=122
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Dm
% instrumental
V: Vocal
"Dm"z16|"Dm"z16|"C"z16|"Bb"z16|
V: Ins
d3f3g2 z2a2g2f2|e2d2z2A2 c3d3z2|c3e3g2 z2f2e2d2|B3d3f2 z2e2d2c2|
V: Vocal
"Dm"z16|"F"z16|"Gm"z16|"A7"z16|
V: Ins
d2z2a3g f2d2z2c2|f3a3c'2 z2a2g2f2|g3b3d'2 z2c'2b2a2|a3g3e2 ^c4z4|
V: Vocal
"Dm"z16|"C"z16|"Bb"z16|"C"z16|
V: Ins
a2z2d'2c'2 a2g2f2z2|g2z2c'2b2 g2f2e2z2|f3g3a2 z2f2d2B2|c3e3g2 c'2g2e2c2|
V: Vocal
"Gm"z16|"Dm"z16|"Eb"z16|"A7"z16|
V: Ins
g3a3b2 z2a2g2d2|f3g3a2 z2g2f2d2|_e3g3b2 z2g2_e2d2|^c2e2a2^c'2 a4z4|
V: Vocal
"Dm"z16|"Dm"z16|"C"z16|"Bb"z16|
V: Ins
d'3c'3a2 z2g2f2d2|f2g2a2z2 d'2a2g2f2|c'3b3g2 z2f2e2c2|b3a3f2 z2g2a2b2|
V: Vocal
"Gm"z16|"A7"z16|"Dm"z16|"Dm"z16|
V: Ins
g2z2b3a g2f2e2d2|e3^c3A2 z2A2c2e2|d3f3a2 d'4z4|a2g2f2e2 d4z4|
"""

ABC_B2 = """X:1
T:Orbital Vanguard Rev2 B
M:4/4
L:1/16
Q:1/4=123
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Dm
% instrumental
V: Vocal
"Dm"z16|"C"z16|"Dm"z16|"Bb"z16|
V: Ins
D2z2d3c A2z2F3G|C2z2c3B G2z2E4|d2f2a2z2 g2f2d2z2|B,2z2B3A F2z2D4|
V: Vocal
"Gm"z16|"Dm"z16|"C"z16|"A7"z16|
V: Ins
g3a3b2 z4d'4|a3g3f2 z4d4|c'2g2e2z2 g2e2c2z2|a4z2e2 ^c4z4|
V: Vocal
"Dm"z16|"F"z16|"G"z16|"Bb"z16|
V: Ins
d3f3a2 z2g2f2e2|f3a3c'2 z4a4|g3=b3d'2 z2=b2g2d2|f2d2B2z2 f2d2B2z2|
V: Vocal
"Dm"z16|"C"z16|"Eb"z16|"A7"z16|
V: Ins
a2z2d'3c' a2g2f2d2|g2z2c'3b g2f2e2c2|_e3g3b2 z4_e'4|^c'4a4 e4z4|
V: Vocal
"Dm"z16|"Bb"z16|"C"z16|"Dm"z16|
V: Ins
d'2z2a3g f2d2z2A2|b2z2f3e d2B2z2F2|c'2z2g3f e2c2z2G2|d'4a4 d4z4|
V: Vocal
"Gm"z16|"A7"z16|"Dm"z16|"Dm"z16|
V: Ins
g3b3d'2 z2c'2b2a2|a3g3e2 ^c2e2a2z2|d'3a3f2 d2z2A2z2|d8 z8|
"""

ABC_C2 = """X:1
T:Orbital Vanguard Rev2 C
M:4/4
L:1/16
Q:1/4=122
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Dm
% instrumental
V: Vocal
"Dm"z16|"Dm"z16|"C"z16|"Bb"z16|
V: Ins
d3f3a2 z2g2f2d2|A2d2f2z2 e2d2c2A2|c3e3g2 z2f2e2c2|B3d3f2 z2d2B2F2|
V: Vocal
"Gm"z16|"F"z16|"Eb"z16|"A7"z16|
V: Ins
g3a3b2 z2a2g2d2|f4a4 c'4z4|_e3g3b2 z2a2g2_e2|a8 ^c4z4|
V: Vocal
"Dm"z16|"C"z16|"Bb"z16|"F"z16|
V: Ins
a6g2 f4d4|g6f2 e4c4|f3g3a2 b2a2g2f2|a4c'4 f4z4|
V: Vocal
"Gm"z16|"Dm"z16|"C"z16|"A7"z16|
V: Ins
g2b2d'2z2 c'2b2a2g2|f2a2d'2z2 c'2a2f2d2|e2g2c'2z2 b2g2e2c2|a4e4 ^c4z4|
V: Vocal
"Dm"z16|"C"z16|"Bb"z16|"A7"z16|
V: Ins
d3f3g2 a2z2d'2a2|c3e3g2 c'2z2g2e2|B3d3f2 b2z2f2d2|A3^c3e2 a4z4|
V: Vocal
"Dm"z16|"Bb"z16|"C"z16|"Dm"z16|
V: Ins
d'6a2 f4d4|b6f2 d4B4|c'6g2 e4c4|d'8 z8|
"""

LYRICS_IMMEDIATE = "[instrumental]\n"


def audit_rev2_candidate(wav_path: Path, rid: str, slot: str) -> dict:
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
    stems_full = {}
    stems_first10 = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        sa, ssr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg_full = sa[int(1.0 * ssr) : int(max(2.0, dur - 1.0) * ssr)]
        seg_10 = sa[int(1.0 * ssr) : int(min(10.0, dur) * ssr)]
        stems_full[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg_full ** 2) + 1e-12))), 2)
        stems_first10[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg_10 ** 2) + 1e-12))), 2)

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
        ("A", "ov02_rev2_A2_breakbeat_synthfunk_keys_cfg165_s6201", STYLE_A2, ABC_A2, 1.65, 6201),
        ("B", "ov02_rev2_B2_breakbeat_keys_synthbrass_cfg170_s6202", STYLE_B2, ABC_B2, 1.70, 6202),
        ("C", "ov02_rev2_C2_breakbeat_keys_horn_backing_cfg165_s6203", STYLE_C2, ABC_C2, 1.65, 6203),
    ]
    for slot, _, st, _, _, _ in specs:
        ph = validate_yue2_style_prompt(st)
        print(f"Prompt hygiene {slot}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for slot, rid, style, abc, cfg, seed in specs:
        print(f"\n=== Generating Rev2 Round 2 Candidate {slot} [{rid}] (dur=42s, cfg={cfg}, seed={seed}) ===", flush=True)
        art = run_yue2_native_generation(
            out_dir=RAW_DIR,
            run_id=rid,
            style=style,
            lyrics=LYRICS_IMMEDIATE,
            abc=abc,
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

    out_json = DATA_DIR / "rev2_stage1_round2_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
