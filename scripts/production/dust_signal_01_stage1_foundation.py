#!/usr/bin/env python3
"""DUST SIGNAL — Original Game Soundtrack 01: 'Frontier Command' — Stage 1 Foundation Proof (0:00..1:12).

Proves the first ~72 seconds (`Frontier Signal` 8 bars -> `Deployment` 16 bars -> `Iron Battalion` 10 bars,
112 BPM, D minor, 100% pure instrumental — ZERO vocals) across 3 controlled candidates (2 explicit ABC Score
+ `cot="full"` runs + 1 self-planned `cot="full"` control run, hard cap <= 6) BEFORE extending to the full
4:00–4:30 soundtrack.

All musical DNA comes from our ear-audited Terran Theme 3 reference principles without copying any melody,
riff, key, or tempo (new key: D minor, new tempo: 112 BPM, 100% original 4-bar Frontier Command motif).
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

OUT_ROOT = REPO_ROOT / "outputs/exports/DUST_SIGNAL_01_Frontier_Command"
S1_DIR = OUT_ROOT / "01_stage1_foundation"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_s1"
)
S1_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

# Positive-only, zero-vocal-trigger style prompt (zero 'vocal'/'voice'/'sing'/'chorus'/'lyric'/'no vocals'/'StarCraft')
STYLE_STAGE1 = (
    "pure instrumental sci-fi military strategy game soundtrack, progressive rock band fused with live symphonic orchestra, "
    "112 bpm, D minor (Dm-Bb-C-Dm-F-Gm-A7), 4/4 steady rock groove, "
    "opening briefly for 16 seconds with a wide atmospheric analog synthesizer drone, spacious clean electric guitar notes, "
    "and deep cello pedal tone evoking a vast desert frontier outpost, "
    "then launching decisively into a memorable, tight overdriven electric guitar riff with warm tube amp overdrive, "
    "palm-muted chugs alternating with resonant open power chords, locked tightly with punchy human acoustic rock drums "
    "(solid kick, crisp snare, riding hi-hat, tom fills) and articulate picked electric bass, "
    "followed around 50 seconds by heroic French horns, deep low brass, and driving cello ostinatos answering the electric guitar "
    "in rich orchestral call-and-response, restrained futuristic analog pad textures underneath, "
    "live human band interplay, clear wide stereo production, pure instrumental"
)

# Pure instrumental section headers ONLY — ZERO lyric words!
LYRICS_PURE_INST = """[intro]

[instrumental]

[instrumental]
"""

# Original 112 BPM D minor 34-bar Stage 1 ABC Score (~72.9s):
#   Bars 1-8   (0:00-0:17.1): Frontier Signal — wide desert drone + clean guitar motif preview
#   Bars 9-24  (0:17.1-0:51.4): Deployment — main overdriven guitar riff + tight human rock drums & bass
#   Bars 25-34 (0:51.4-1:12.9): Iron Battalion — French horn & strings answering the guitar motif!
# Single-line V: Ins with explicit chord symbols (NO bracket chords; V: Vocal all rests so zero vocals generate!)
ABC_STAGE1 = """X:1
T:DUST SIGNAL 01 - Frontier Command (Stage 1 Foundation)
M:4/4
L:1/8
Q:1/4=112
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Dm
% Frontier_Signal_Intro_8bars
V: Vocal
"Dm"z8|"Dm"z8|"Bb"z8|"C"z8|
V: Ins
D4 A4|F6 G2|B,4 F4|E6 C2|
V: Vocal
"Dm"z8|"F"z8|"Gm"z8|"A7"z8|
V: Ins
D4 A2 d2|c4 A4|G4 B2 A2|E6 ^C2|
% Deployment_Main_Guitar_Riff_16bars
V: Vocal
"Dm"z8|"Dm"z8|"Bb"z8|"C"z8|
V: Ins
D2 D2 A2 F2-|F2 G2 A4|B,2 B,2 F2 D2|C2 E2 G2 c2|
V: Vocal
"Dm"z8|"F"z8|"Gm"z8|"A7"z8|
V: Ins
D2 A2 d2 c2|A2 F2 G2 A2|G2 B2 A2 G2|E2 ^C2 A,4|
V: Vocal
"Dm"z8|"Dm"z8|"Bb"z8|"C"z8|
V: Ins
D2 D2 A2 F2-|F2 G2 A2 d2|B,2 F2 B2 A2|G2 E2 C2 G2|
V: Vocal
"Dm"z8|"F"z8|"Gm"z8|"A7"z8|
V: Ins
d2 A2 f2 e2|c2 A2 F2 A2|G2 A2 B2 d2|^c4 A4|
% Iron_Battalion_Orchestra_Answers_10bars
V: Vocal
"Dm"z8|"Bb"z8|"C"z8|"Dm"z8|
V: Ins
d4 a4|f6 e2|g4 e2 c2|d6 A2|
V: Vocal
"Gm"z8|"Dm"z8|"Bb"z8|"A7"z8|
V: Ins
B4 d2 c2|A4 F2 D2|F4 B2 A2|e4 ^c4|
V: Vocal
"Dm"z8|"C"z8|
V: Ins
d2 D2 A2 f2|e2 c2 g4|
"""


def audit_candidate(wav_path: Path, rid: str) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    ai = scan_audio_integrity(arr, sr)

    # Tempo & key check
    y22 = librosa.resample(arr.mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    # Dynamic arc (intro 0-16s vs deployment 20-50s vs iron battalion 52-end)
    def rms_win(t0: float, t1: float) -> float:
        seg = arr[int(t0 * sr) : min(len(arr), int(t1 * sr))]
        return round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2) if len(seg) > 0 else -99.0

    arc = {
        "intro_0_16s_db": rms_win(1.0, 16.0),
        "deploy_20_48s_db": rms_win(20.0, 48.0),
        "iron_50_end_db": rms_win(50.0, dur - 1.0),
    }

    # CPU Demucs 6s audit (especially vocal leakage + guitar/drums/bass/other presence!)
    sep_dir = S1_DIR / "demucs_audit" / rid
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu",
             "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    stems = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        s_arr, s_sr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = s_arr[int(18 * s_sr) : min(len(s_arr), int((dur - 1.0) * s_sr))]
        stems[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)

    # Full-bandwidth 44.1k/192k audition MP3 (entire ~72s clip!)
    mp3 = AUD_DIR / f"{rid}_full.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path),
         "-ar", "44100", "-ac", "2", "-b:a", "192k", str(mp3)],
        check=True,
    )
    return {
        "runId": rid,
        "wavPath": str(wav_path),
        "auditionMp3": str(mp3),
        "durationSec": round(dur, 2),
        "measuredBpm": bpm,
        "audioIntegrity": ai["verdict"],
        "peakDbfs": round(20.0 * np.log10(max(float(np.max(np.abs(arr))), 1e-12)), 2),
        "dynamicArcDb": arc,
        "demucsStems18sToEndDb": stems,
        "zeroVocalClean": stems["vocals"] < -36.0,
    }


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_STAGE1)
    assert ph["safeForYue2"], f"Style prompt failed YuE2 hygiene check: {ph}"
    print("Style prompt hygiene check PASSED:", ph, flush=True)

    runs = [
        ("ds01_s1_A_abc_cfg145_s8101", ABC_STAGE1, 1.45, 8101),
        ("ds01_s1_B_abc_cfg165_s8102", ABC_STAGE1, 1.65, 8102),
        ("ds01_s1_C_selfplan_cfg145_s8103", "", 1.45, 8103),
    ]
    results = []
    for rid, abc_text, cfg, sd in runs:
        print(f"\n>>> Generating Stage 1 Candidate {rid} (abc={'YES' if abc_text else 'SELF_PLAN'}, cfg={cfg}, seed={sd}, dur=72s)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=S1_DIR,
            style=STYLE_STAGE1,
            lyrics=LYRICS_PURE_INST,
            abc=abc_text,
            cot="full",
            duration_sec=72.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=1200,
        )
        res = audit_candidate(Path(art.wav_path), rid)
        res["stopReason"] = art.stop_reason
        res["cfgScale"] = cfg
        res["seed"] = sd
        res["abcMode"] = "explicit_original_abc" if abc_text else "cot_full_self_planned"
        results.append(res)
        print(
            f"  [{rid}] dur={res['durationSec']}s | BPM={res['measuredBpm']} | AudioInt={res['audioIntegrity']} | "
            f"arc={res['dynamicArcDb']} | stems={res['demucsStems18sToEndDb']} | zeroVocal={res['zeroVocalClean']}",
            flush=True,
        )

    out_json = REPO_ROOT / "docs/production-tests/dust_signal_data/stage1_foundation_candidates.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved Stage 1 candidate audit JSON: {out_json}", flush=True)


if __name__ == "__main__":
    main()
