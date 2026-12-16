#!/usr/bin/env python3
"""DUST SIGNAL OST 02 — 'Orbital Vanguard' REVISION 02 — Round 3 (Dark Gritty 1990s Sci-Fi Military RTS Fix).

Diagnosis from Round 2 (`A2`, `B2`, `C2`):
  - HUGE technical win: 24-bar no-intro syncopated ABC + breakbeat drum machine completely solved BOTH Round 1 failures:
    * Exact 123.05 BPM lock across all 3 candidates!
    * Immediate punchy drums inside 0..10s (`-25.0`, `-22.2`, `-24.6 dB`)!
    * Prominent 90s digital keyboard lead + synth bass, ZERO violin/flute/fantasy-orchestra, ZERO 4-on-the-floor EDM!
  - Composition flaw caught by direct ear audit: `"synth-funk"` / `"jazz-rock fusion"` / `"bouncy funky"` + bright major
    chords (`C`, `F`, `G`) made `A2`/`B2`/`C2` sound slightly upbeat/arcade-funk instead of DARK, GRITTY, BROODING,
    MYSTERIOUS 1990s SCI-FI MILITARY SPACE WAR (*StarCraft Terran Theme 2* + *DUST SIGNAL*)!

Targeted Composition Fix for Round 3 (`A3`, `B3`, `C3`):
  1. Remove ALL upbeat/jazz/funk words (`funky`, `bouncy`, `jazz-rock`); anchor squarely in DARK 1990s industrial
     breakbeat & retro sci-fi military RTS electronic workstation soundtracks (`gritty`, `dark`, `brooding`, `metallic`,
     `ominous`, `tactical space war`).
  2. Replace bright major chords with dark minor / Phrygian / chromatic pedal sci-fi RTS harmony (`Dm - Eb - Gm - A7 - Bb - Edim`)
     and sharp angular syncopated keyboard motifs with chromatic half-steps (`D - Eb - F - E - D`), stark fifths, and rests!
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

# Candidate A3: Dark Retro-Futuristic 90s Sci-Fi RTS Electronic Keyboard Lead + Dark Analog Synth Bass + Industrial Breakbeat
STYLE_A3 = (
    "Pure instrumental dark retro futuristic 1990s sci-fi real-time strategy game soundtrack, 122 bpm, D minor Phrygian, "
    "dark 1990s industrial breakbeat and keyboard-driven sci-fi military electronica, "
    "starting immediately on beat one with punchy gritty electronic breakbeat drums, tight dry kick, crisp metallic snare, "
    "syncopated industrial hi-hats, and sharp electronic drum fills every four bars, "
    "dark brooding moving resonant analog synth bassline locked tightly to the beat, "
    "prominent sharp 1990s Roland and Yamaha FM digital synthesizer lead playing an angular mysterious sci-fi melody, "
    "intricate gritty FM keyboard riffs, icy rhythmic digital plucks, and cold metallic synth bells, "
    "urgent dark tactical command atmosphere, compact dry 1990s studio production"
)

# Candidate B3: Dark Sci-Fi RTS Electronic Keyboard Lead + Complex Industrial Breakbeat + Ominous Punchy Synth Brass
STYLE_B3 = (
    "Pure instrumental dark retro futuristic 1990s sci-fi military real-time strategy game soundtrack, 123 bpm, D minor Phrygian, "
    "dark 1990s industrial breakbeat and sinister synth-brass workstation electronica, "
    "starting immediately on beat one with complex syncopated industrial electronic drums, punchy dry snare, metallic digital percussion, "
    "and aggressive dark syncopated analog synth bass, "
    "prominent edgy 1990s digital synthesizer keyboard lead and rapid metallic FM keyboard plucks "
    "trading tense call-and-response phrases with powerful dark staccato synthetic brass stabs and menacing synth-brass horn chords, "
    "brooding military fleet tension, evolving dark keyboard riffs and tight drum fills, compact studio production"
)

# Candidate C3: Dark Sci-Fi RTS Electronic Keyboard Lead + Breakbeat + Synth Bass + Restrained Dark Heroic French Horn & Low Cello Pulse
STYLE_C3 = (
    "Pure instrumental dark retro futuristic 1990s sci-fi real-time strategy game soundtrack, 122 bpm, D minor, "
    "dark 1990s industrial breakbeat workstation electronica with restrained dark military brass accompaniment, "
    "starting immediately on beat one with tight syncopated electronic breakbeat drums, punchy metallic snare, offbeat hi-hats, "
    "and dark pulsing moving analog synth bass, "
    "prominent sharp 1990s digital synthesizer keyboard lead, gritty FM keyboard riffs, icy rhythmic digital plucks, and cold metallic synth bells "
    "leading the main theme throughout, "
    "backed darkly in the mid-low register by short brooding heroic French horn accents, dark synth-brass hits, and tight low staccato cello pulse "
    "adding space-war gravity without overpowering the electronic keyboards, compact studio production"
)

# Dark Phrygian / Minor Tactical Sci-Fi RTS 24-bar ABCs (ZERO cheerful major C-F-G pop shifts!)
ABC_A3 = """X:1
T:Orbital Vanguard Rev2 A3 Dark RTS
M:4/4
L:1/16
Q:1/4=122
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Dm
% instrumental
V: Vocal
"Dm"z16|"Dm"z16|"Eb"z16|"Dm"z16|
V: Ins
D3A3_B2 z2A2F2D2|_E2D2z2A,2 D3F3z2|_E3G3_B2 z2A2G2_E2|D3F3A2 z4D4|
V: Vocal
"Dm"z16|"Gm"z16|"Eb"z16|"A7"z16|
V: Ins
d2z2_e3d A2z2F2D2|G3_B3d2 z2c2_B2G2|_e3d3_B2 z2G2_E2D2|A3G3E2 ^C4z4|
V: Vocal
"Dm"z16|"Dm"z16|"Bb"z16|"A7"z16|
V: Ins
a2z2_b2a2 f2d2z2A2|d3_e3f2 z2e2d2A2|_b2z2f2d2 _B3d3f2|a3g3e2 ^c2e2a2z2|
V: Vocal
"Gm"z16|"Eb"z16|"Dm"z16|"A7"z16|
V: Ins
g3a3_b2 z2a2g2d2|_e3g3_b2 z2g2_e2d2|f3_e3d2 z2A2F2D2|E3^C3A,2 A4z4|
V: Vocal
"Dm"z16|"Eb"z16|"Gm"z16|"A7"z16|
V: Ins
d'3_e'3d'2 z2a2f2d2|_b3a3g2 z2_e2d2_B2|g3_b3d'2 z2c'2_b2g2|a3g3e2 ^c4z4|
V: Vocal
"Dm"z16|"Bb"z16|"Eb"z16|"Dm"z16|
V: Ins
d'2z2a3f d2z2A2F2|_B3d3f2 a2z2f2d2|_e3d3_B2 G2z2_E2z2|D8 z8|
"""

ABC_B3 = """X:1
T:Orbital Vanguard Rev2 B3 Dark SynthBrass
M:4/4
L:1/16
Q:1/4=123
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Dm
% instrumental
V: Vocal
"Dm"z16|"Eb"z16|"Dm"z16|"A7"z16|
V: Ins
D2z2d3_e A2z2F4|_E2z2_e3d _B2z2G4|d2f2a2z2 _b2a2f2z2|A,2z2A3G E2z2^C4|
V: Vocal
"Dm"z16|"Gm"z16|"Eb"z16|"A7"z16|
V: Ins
a3_b3a2 z4d'4|g3a3_b2 z4g4|_e'2_b2g2z2 _b2g2_e2z2|a4z2e2 ^c4z4|
V: Vocal
"Dm"z16|"Dm"z16|"Bb"z16|"Edim"z16|
V: Ins
d3_e3f2 z2_e2d2A2|d2z2a3f d2z2A4|_b3a3f2 z4d4|g2e2_B2z2 g2e2_B2z2|
V: Vocal
"Dm"z16|"Eb"z16|"Gm"z16|"A7"z16|
V: Ins
a2z2d'3_e' a2g2f2d2|_b2z2_e'3d' _b2g2_e2_B2|g3_b3d'2 z4g'4|e'4^c'4 a4z4|
V: Vocal
"Dm"z16|"Bb"z16|"Eb"z16|"A7"z16|
V: Ins
d'2z2a3f d2z2A2z2|_b2z2f3d _B2z2F2z2|_e'2z2_b3g _e2z2_B2z2|a4e4 ^c4z4|
V: Vocal
"Dm"z16|"Gm"z16|"Eb"z16|"Dm"z16|
V: Ins
d'3a3f2 z2_e2d2A2|g3_b3d'2 z2_b2g2d2|_e3g3_b2 z4_e4|d8 z8|
"""

ABC_C3 = """X:1
T:Orbital Vanguard Rev2 C3 Dark Electronic Horn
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
d3_e3f2 z2d2A2F2|g4_b4 d'4z4|_b3a3f2 z2d2_B2F2|a8 ^c4z4|
V: Vocal
"Dm"z16|"Eb"z16|"Gm"z16|"Dm"z16|
V: Ins
a6_b2 a4f4|g6_e2 _b4g4|g3a3_b2 d'2_b2a2g2|a4d'4 f4z4|
V: Vocal
"Bb"z16|"Gm"z16|"Eb"z16|"A7"z16|
V: Ins
f2_b2d'2z2 _b2f2d2_B2|g2_b2d'2z2 c'2_b2g2d2|_e2g2_b2z2 g2_e2_B2G2|a4e4 ^c4z4|
V: Vocal
"Dm"z16|"Eb"z16|"Gm"z16|"A7"z16|
V: Ins
d3_e3f2 a2z2d'2a2|_e3g3_b2 _e'2z2_b2g2|g3_b3d'2 g'2z2d'2_b2|a3^c'3e'2 a4z4|
V: Vocal
"Dm"z16|"Bb"z16|"Eb"z16|"Dm"z16|
V: Ins
d'6a2 f4d4|_b6f2 d4_B4|_e'6_b2 g4_e4|d'8 z8|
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
        ("A", "ov02_rev2_A3_dark_rts_keys_edrums_cfg170_s6301", STYLE_A3, ABC_A3, 1.70, 6301),
        ("B", "ov02_rev2_B3_dark_rts_keys_synthbrass_cfg175_s6302", STYLE_B3, ABC_B3, 1.75, 6302),
        ("C", "ov02_rev2_C3_dark_rts_keys_horn_cello_cfg170_s6303", STYLE_C3, ABC_C3, 1.70, 6303),
    ]
    for slot, _, st, _, _, _ in specs:
        ph = validate_yue2_style_prompt(st)
        print(f"Prompt hygiene {slot}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    results = []
    for slot, rid, style, abc, cfg, seed in specs:
        print(f"\n=== Generating Rev2 Round 3 Dark RTS Candidate {slot} [{rid}] (dur=42s, cfg={cfg}, seed={seed}) ===", flush=True)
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

    out_json = DATA_DIR / "rev2_stage1_round3_dark_rts_candidates.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
