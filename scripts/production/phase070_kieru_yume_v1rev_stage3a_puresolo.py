#!/usr/bin/env python3
"""v1-Rev Stage 3A Zero-Vocal Upgrade — 50s Continuous Explosive Psychedelic Guitar Solo (`s7603`, `s7604`).

Why:
  - `s7602` had jaw-dropping guitar tone (`guitar=-17.75 dB`) inside `s7101`'s exact `76 BPM` `Bb major` band,
    but because we included 2 Bridge lyric lines in `LYRICS_SOLO`, YuE2 re-sang those 2 lines at 48-58s!
  - Fix: pass ONLY `[instrumental]` (ZERO lyric words!) while keeping `s7501`'s final 16s Bridge->resolve context
    (`[125.20s..141.20s]`) so the entire 50-second solo (`4:01.2..4:51.2`) is 100% non-stop, weeping -> screaming,
    explosive psychedelic electric guitar solo with ZERO vocals (`vocals < -55 dB`)!
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.continuity.continuation import trim_semantic_tokens_for_range
from engine.production_intelligence import (
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

REV_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev"
S2_DIR = REV_DIR / "02_stage2_interlude_v2_huge_ch2_bridge"
OUT_SOLO = REV_DIR / "03_stage3a_explosive_guitar_solo"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v1rev_s3")
OUT_SOLO.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

S2_RAW_TOKENS = S2_DIR / "kieru_v1rev_s2_A_cfg120_s7501_tokens.csv"
SOLO_CTX_START_RAW = 125.20  # Last 16s of Bridge climax -> exact `-82.6 dB` beat at 141.20s (full 241.20s)
SOLO_CTX_END_RAW = 141.20

STYLE_SOLO_PURE = (
    "pure instrumental explosive psychedelic rock electric guitar solo climax, "
    "Hwang Soyoon So!YoON! Hwal Hwal, Pink Floyd David Gilmour and Kinoko Teikoku inspired, "
    "76 bpm, Bb major (Ebmaj7-Dm7-Cm7-Bbmaj7), "
    "erupting with a thunderous live acoustic drum fill into a massive crushing wall of thick warm Big Muff "
    "shoegaze fuzz distortion rhythm guitars, deep pulsing electric bass, and crashing wash cymbals, "
    "fronted continuously from start to finish by a long weeping screaming expressive distorted lead electric guitar solo "
    "with dramatic crying sustained high pitch bends, soulful vibrato, soaring upper-octave feedback climax, "
    "and relentless rising psychedelic intensity building to an epic stadium climax, "
    "pure instrumental live analog rock band"
)

# ZERO lyric words — pure `[instrumental]` ONLY so YuE2 NEVER re-sings any lyrics!
LYRICS_PURE_INST = """[instrumental]
"""

# 76 BPM K:Bb: 5-bar prefix (~15.8s matching 16.0s slice) + 16 bars (~50.5s) non-stop escalating guitar solo!
ABC_SOLO_PURE = """X:1
T:Kieru Yume v1-Rev Pure 50s Explosive Psychedelic Guitar Solo
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_5bars
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z16|"Ebmaj7"z16|"Bbmaj7"z16|
V: Ins
Z5|
% solo_wave1_weeping_s7101_motif_8bars
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z16|"Bbmaj7"z16|
V: Ins
d16|z4f4c4d4|B16|z4a4f4c4|
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z16|"Bbmaj7"z16|
V: Ins
d12f2g2|a8f4d4|g8f4d4|f12a4|
% solo_wave2_roaring_climax_8bars
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z16|"Bbmaj7"z16|
V: Ins
b12a2b2|c'8a4f4|g12b2g2|f8d4f4|
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z8"F7"z8|"Bbmaj7"z16|
V: Ins
d'12c'2b2|c'8a4f4|g8a4c'4|b16|
"""


def audit_stems(wav_path: Path, tag: str, t0: float, t1: float) -> dict:
    sep_dir = OUT_SOLO / "demucs_audit" / tag
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu",
             "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    out = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        arr, sr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = arr[int(t0 * sr) : min(len(arr), int(t1 * sr))]
        out[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
    return out


def make_mp3(wav_path: Path, mp3_path: Path, ss: float, dur: float) -> str:
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{dur:.2f}",
         "-i", str(wav_path), "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3_path)],
        check=True,
    )
    return str(mp3_path)


def main() -> None:
    ph = validate_yue2_style_prompt(STYLE_SOLO_PURE)
    assert ph["safeForYue2"], f"Prompt blocked: {ph}"

    s2_tok = S2_RAW_TOKENS.read_text(encoding="utf-8").strip()
    ctx_tok_csv, act_s, act_e, n_toks = trim_semantic_tokens_for_range(
        s2_tok, source_start_sec=SOLO_CTX_START_RAW, source_end_sec=SOLO_CTX_END_RAW
    )
    pref_dur = round(act_e - act_s, 3)
    print(f"[Pure Solo Context] raw [{act_s}s..{act_e}s] = {n_toks} frames ({pref_dur}s)", flush=True)

    rows = []
    for rid, cfg, sd in [
        ("kieru_v1rev_s3a_puresolo_C_cfg16_s7603", 1.60, 7603),
        ("kieru_v1rev_s3a_puresolo_D_cfg18_s7604", 1.80, 7604),
    ]:
        print(f"\n>>> Generating {rid} (cfg={cfg}, seed={sd}, dur=67s -> 51s pure solo)...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_SOLO,
            style=STYLE_SOLO_PURE,
            lyrics=LYRICS_PURE_INST,
            abc=ABC_SOLO_PURE,
            cot="off",
            duration_sec=67.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            source_tokens_csv=ctx_tok_csv,
            source_start_sec=0.0,
            source_end_sec=pref_dur,
            parent_run_id="kieru_v1rev_s2_A_bridge_slice_16s",
            parent_wav_for_exact_prefix=None,
            timeout_sec=1200,
        )
        wav = Path(art.wav_path)
        stems = audit_stems(wav, rid, t0=pref_dur + 1.0, t1=art.duration_sec - 0.5)
        mp3_1 = make_mp3(wav, AUD_DIR / f"{rid}_p1_12_45s.mp3", ss=12.0, dur=33.0)
        mp3_2 = make_mp3(wav, AUD_DIR / f"{rid}_p2_40_end.mp3", ss=40.0, dur=30.0)
        print(f"  {rid}: dur={art.duration_sec}s stop={art.stop_reason} stems={stems}", flush=True)
        rows.append({
            "runId": rid, "wavPath": str(wav), "durationSec": art.duration_sec,
            "stopReason": art.stop_reason, "soloStemsDb": stems, "slices": [mp3_1, mp3_2],
        })

    out_json = OUT_SOLO / "kieru_v1rev_puresolo_summary.json"
    out_json.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved {out_json}", flush=True)


if __name__ == "__main__":
    main()
