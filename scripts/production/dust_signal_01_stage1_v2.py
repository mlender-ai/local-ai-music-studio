#!/usr/bin/env python3
"""DUST SIGNAL — 01 'Frontier Command' — Stage 1 Foundation v2 (Candidates D, E, F — completing 6-candidate budget).

Diagnosis from Candidates A/B/C:
  - A/B failed because bright scalar 8th-note V:Ins melodies over Dm-Bb-C-F triggered cheesy 80s pop/sax synth leads.
  - C (cot="full", self-planned) proved YuE2 generates jaw-dropping authentic desert tube-amp electric guitar & live
    rock drums with ZERO vocals (-75.9 dB), but drifted to 76 BPM blues-rock without symphonic orchestra (-52 dB other).

Targeted Fix for D, E, F:
  - Lock 112 BPM D minor dark military symphonic progressive rock sonic identity (heavy overdriven electric guitar
    riffs, palm-muted chugs, punchy human acoustic rock drums, articulate electric bass, heroic French horns, deep
    cello ostinatos, sweeping strings, subtle analog sci-fi synth pads — ZERO pop/sax, ZERO vocal triggers!).
  - D (self-plan cot="full", cfg=1.50, seed=8201): 112 BPM D minor symphonic progressive rock, 16s desert intro -> heavy guitar + orchestra!
  - E (self-plan cot="full", cfg=1.65, seed=8202): slightly heavier progressive rock guitar + heroic French horn & cello emphasis!
  - F (dark rhythmic riff ABC + cot="full", cfg=1.50, seed=8203): low-register syncopated D-minor pedal guitar riff + heroic horn chord progression (Dm-C-Bb-A7 / Dm-Eb-C-A7)!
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

STYLE_D = (
    "pure instrumental cinematic progressive rock and symphonic metal-rock sci-fi military game soundtrack, "
    "112 bpm, D minor, driving 4/4 rock time, "
    "beginning with a dark desert sci-fi analog synthesizer drone, atmospheric clean electric guitar notes, and deep cello pedal for 12 seconds, "
    "then exploding into a powerful, memorable overdriven electric guitar riff with warm Marshall tube amp distortion, "
    "tight palm-muted rhythm guitar chugs alternating with heavy open power chords, "
    "locked with hard-hitting human acoustic rock drums, punchy kick and snare, riding cymbals, and growling picked electric bass, "
    "fused seamlessly with a monumental symphonic orchestra of heroic French horns, low brass trombones, aggressive cello ostinatos, "
    "and dramatic soaring strings answering the electric guitar riffs in military call-and-response, "
    "vast desert battlefield tension, heroic command theme, studio progressive rock and orchestral soundtrack production, pure instrumental"
)

STYLE_E = (
    "pure instrumental symphonic progressive rock sci-fi war soundtrack, Dream Theater and Hans Zimmer inspired orchestration, "
    "112 bpm, D minor, tight driving 4/4 human rock groove, "
    "opening briefly with haunting desert analog synth pad, deep low strings, and resonant clean electric guitar motif, "
    "rapidly building with thunderous tom fill into heavy dual-tracked distorted rhythm electric guitars, expressive melodic lead electric guitar, "
    "tight acoustic rock drums, punchy electric bass, heroic French horn fanfare, thunderous low brass, and urgent string ostinatos, "
    "dark futuristic desert frontier atmosphere, gripping memorable rock guitar riff trading phrases with symphonic brass and strings, "
    "clear wide dynamic studio mix, pure instrumental"
)

LYRICS_PURE_INST = """[intro]

[instrumental]

[instrumental]
"""

# Dark, heavy D-minor rhythmic guitar/horn riff skeleton (low-mid register D2-A3, syncopated 16th/8th palm-mute feel!)
ABC_DARK_RIFF = """X:1
T:DUST SIGNAL 01 - Frontier Command (Dark Symphonic Prog-Rock)
M:4/4
L:1/8
Q:1/4=112
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Dm
% Frontier_Signal_Intro_8bars
V: Vocal
"Dm"z8|"Dm"z8|"Bb"z8|"A7"z8|
V: Ins
D4 z2 A,2|D6 F2|B,4 F4|E4 ^C4|
V: Vocal
"Dm"z8|"C"z8|"Bb"z8|"A7"z8|
V: Ins
D4 A2 F2|E6 C2|D4 B,4|A,8|
% Deployment_Heavy_Riff_16bars
V: Vocal
"Dm"z8|"Dm"z8|"C"z8|"Bb"z8|
V: Ins
D2 D2 z D A2|D2 D2 F2 E2|C2 C2 z C G2|B,2 B,2 F2 D2|
V: Vocal
"Dm"z8|"Dm"z8|"Gm"z8|"A7"z8|
V: Ins
D2 D2 z D A2|F2 G2 A2 d2|G2 G2 B2 A2|E4 ^C4|
V: Vocal
"Dm"z8|"Dm"z8|"C"z8|"Bb"z8|
V: Ins
D2 D2 z D A2|D2 D2 F2 G2|C2 C2 G2 E2|B,2 D2 F2 B2|
V: Vocal
"Gm"z8|"Dm"z8|"Eb"z8|"A7"z8|
V: Ins
G2 A2 B2 G2|A2 F2 D4|_E4 G2 B2|A4 ^c4|
% Iron_Battalion_Horns_And_Guitars_10bars
V: Vocal
"Dm"z8|"Bb"z8|"C"z8|"Dm"z8|
V: Ins
d6 A2|B4 F4|c6 G2|A8|
V: Vocal
"Gm"z8|"F"z8|"Eb"z8|"A7"z8|
V: Ins
G4 B2 d2|c4 A4|_B4 G2 _E2|A6 ^c2|
V: Vocal
"Dm"z8|"Dm"z8|
V: Ins
d2 D2 A2 F2|D8|
"""


def audit_candidate(wav_path: Path, rid: str) -> dict:
    arr, sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    dur = len(arr) / float(sr)
    # Check peak & trim copy for AudioIntegrity check (raw yue-synth float32 can exceed 0 dBFS losslessly)
    peak_raw = float(np.max(np.abs(arr)))
    arr_trim = arr * (0.89 / max(peak_raw, 1e-9)) if peak_raw > 0.95 else arr
    ai = scan_audio_integrity(arr_trim, sr)

    y22 = librosa.resample(arr.mean(axis=1), orig_sr=sr, target_sr=22050)
    tempo, _ = librosa.beat.beat_track(y=y22, sr=22050)
    bpm = round(float(np.atleast_1d(tempo)[0]), 2)

    def rms_win(t0: float, t1: float) -> float:
        seg = arr[int(t0 * sr) : min(len(arr), int(t1 * sr))]
        return round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2) if len(seg) > 0 else -99.0

    arc = {
        "intro_0_16s_db": rms_win(1.0, 16.0),
        "deploy_20_48s_db": rms_win(20.0, 48.0),
        "iron_50_end_db": rms_win(50.0, dur - 1.0),
    }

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

    mp3 = AUD_DIR / f"{rid}_full.mp3"
    # Normalize gently when encoding MP3 audition clip so raw float32 >0dB peaks never clip in MP3!
    tmp_norm = S1_DIR / f"_tmp_{rid}_norm.wav"
    sf.write(str(tmp_norm), arr_trim.astype(np.float32), sr, format="WAV", subtype="PCM_24")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp_norm),
         "-ar", "44100", "-ac", "2", "-b:a", "192k", str(mp3)],
        check=True,
    )
    tmp_norm.unlink(missing_ok=True)
    return {
        "runId": rid,
        "wavPath": str(wav_path),
        "auditionMp3": str(mp3),
        "durationSec": round(dur, 2),
        "measuredBpm": bpm,
        "audioIntegrityTrimmed": str(ai["verdict"]),
        "rawPeakDbfs": round(20.0 * np.log10(max(peak_raw, 1e-12)), 2),
        "dynamicArcDb": arc,
        "demucsStems18sToEndDb": stems,
        "zeroVocalClean": bool(stems["vocals"] < -36.0),
    }


def main() -> None:
    for lbl, st in [("STYLE_D", STYLE_D), ("STYLE_E", STYLE_E)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"{lbl} failed hygiene: {ph}"
    print("Style D & E prompt hygiene PASSED.", flush=True)

    runs = [
        ("ds01_s1_D_symphprog_self_cfg150_s8201", STYLE_D, "", 1.50, 8201),
        ("ds01_s1_E_symphprog_self_cfg165_s8202", STYLE_E, "", 1.65, 8202),
        ("ds01_s1_F_darkriff_abc_cfg150_s8203", STYLE_D, ABC_DARK_RIFF, 1.50, 8203),
    ]
    results = []
    for rid, style_txt, abc_text, cfg, sd in runs:
        print(f"\n>>> Generating Stage 1 Candidate {rid} (abc={'YES' if abc_text else 'SELF_PLAN'}, cfg={cfg}, seed={sd}, dur=74s)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=S1_DIR,
            style=style_txt,
            lyrics=LYRICS_PURE_INST,
            abc=abc_text,
            cot="full",
            duration_sec=74.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=1200,
        )
        res = audit_candidate(Path(art.wav_path), rid)
        res["stopReason"] = str(art.stop_reason)
        res["cfgScale"] = float(cfg)
        res["seed"] = int(sd)
        res["abcMode"] = "dark_riff_abc" if abc_text else "cot_full_self_planned"
        results.append(res)
        print(
            f"  [{rid}] dur={res['durationSec']}s | BPM={res['measuredBpm']} | AudioInt={res['audioIntegrityTrimmed']} | "
            f"arc={res['dynamicArcDb']} | stems={res['demucsStems18sToEndDb']} | zeroVocal={res['zeroVocalClean']}",
            flush=True,
        )

    out_json = REPO_ROOT / "docs/production-tests/dust_signal_data/stage1_foundation_candidates_v2.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved Stage 1 v2 candidate audit JSON: {out_json}", flush=True)


if __name__ == "__main__":
    main()
