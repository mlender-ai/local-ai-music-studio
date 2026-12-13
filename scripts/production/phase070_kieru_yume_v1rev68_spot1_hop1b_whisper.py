#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.8 Stage 2 — ZERO-SPLICE Drumless-Whisper Hop 1B From Pure `s9302` & `s9303` 4-Beat Breaks.

Architecture (100% ZERO splice anywhere near 1:40!):
  - Both `v68_h1a_s9302` and `v68_h1a_s9303` continued natively from `s7402[68.00..86.12s]` (end of Verse 1) through
    `裂け目から漏れ出す 微かな息遣い` -> `この夜はなぜ こんなにも深く沈むのか` -> pure instrumental 4-beat break
    with ZERO cut-off at 1:40.
  - Now Hop 1B continues purely from those clean break tokens:
      * Batch A (`s9302[12.00..29.60s]` = `17.60s`, includes `s7402 80..86.12s` for invisible Verse-1 prefix join!)
      * Batch B (`s9303[16.00..35.92s]` = `19.92s`, includes `s7402 84..86.12s` for invisible Verse-1 prefix join!)
  - Explicitly prompts the EXACT beloved 2절 (`h2b_tight_s8605`) arrangement:
      * Drums and bass drop out completely (`low < -32 dB`!) leaving ONLY floating shimmering clean reverb electric guitar
      * Fragile, hushed, intimate whisper `こわれてしまってもいいよ、このままで` -> breathless silent pause -> Chorus 1!
  - Automatically measures `minLow (<180 Hz)` across the whisper window so we immediately confirm true drumless drop!
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.continuity.continuation import trim_semantic_tokens_for_range
from engine.production_intelligence import run_yue2_native_generation, validate_yue2_style_prompt

H1A_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev68_Spot1/hop1a_from_v1"
S9302_TOK = H1A_DIR / "v68_h1a_s9302_cfg128_tokens.csv"
S9303_TOK = H1A_DIR / "v68_h1a_s9303_cfg132_tokens.csv"

OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev68_Spot1/hop1b_drumless_whisper"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v68_hop1b")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

STYLE_V68_H1B = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock ballad, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "continuing seamlessly right out of the 4-beat shimmering clean guitar instrumental break; "
    "drums and bass drop away completely leaving ONLY hushed floating clean reverb electric guitar chords in airy quiet space, "
    "as the exact same fragile intimate breathy Japanese female vocal whispers softly, vulnerably, and achingly "
    "in stripped-back sparse silence, followed by a breathless half-second quiet pause before exploding with crashing "
    "rock drums and heavy fuzz-distorted guitars into the massive soaring chorus, warm crystal-clear studio rock mix"
)

LYRICS_V68_H1B = """[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
[instrumental]
[pre-chorus]
こわれてしまってもいいよ、このままで
[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
"""

ABC_V68_H1B = """X:1
T:v1Rev68 Zero-Splice Drumless Whisper Into Chorus 1
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_PreChorus1_Lines1to2_plus_4beat_instrumental_break
V: Vocal
"Bbmaj7"B8z8|
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z2G2A2B2c4B2A2|"F7"c4B2A2G4z4|
"Ebmaj7"z16|
V: Ins
Z5|E2B2g2f2e4d4|
% NEW_DRUMLESS_INTIMATE_WHISPER_over_ONLY_floating_clean_guitar_then_explosive_Chorus1
V: Vocal
"Dm7"z2A2B2c2d4c2B2|"Cm7"c4B2A2"F7"G6z2|
"Ebmaj7"d8c4B4|"Dm7"c4B2A2B4z4|"Cm7"z2G2A2B2c4d4|"Bbmaj7"d8z8|
V: Ins
Z2|
E2B2e2g2b4e4|D2A2d2f2a4d4|C2G2c2e2g4c4|B,2F2B2d2f4B4|
"""


def run_batch(tag: str, tok_path: Path, s0: float, s1: float, seeds: list[tuple[str, int, float]]) -> list[dict]:
    raw_tok = tok_path.read_text(encoding="utf-8").strip()
    ctx, a, b, n = trim_semantic_tokens_for_range(raw_tok, source_start_sec=s0, source_end_sec=s1)
    pref = round(b - a, 3)
    print(f"\n=== BATCH {tag} ({tok_path.stem}[{a}..{b}s] = {pref}s, {n} frames) ===", flush=True)
    rows = []
    for rid, seed, cfg in seeds:
        out_wav = OUT_DIR / f"{rid}.wav"
        dur_target = round(pref + 15.5, 1)
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_DIR,
                style=STYLE_V68_H1B,
                lyrics=LYRICS_V68_H1B,
                abc=ABC_V68_H1B,
                cot="off",
                duration_sec=dur_target,
                lm_seed=seed,
                seed=seed + 1000,
                steps=28,
                cfg_scale=cfg,
                source_tokens_csv=ctx,
                source_start_sec=0.0,
                source_end_sec=pref,
                parent_run_id=tag,
                parent_wav_for_exact_prefix=None,
                timeout_sec=600,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] dur={sf.info(str(out_wav)).duration:.2f}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s", flush=True)

        arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
        mono = arr.mean(axis=1)
        sos_low = signal.butter(4, 180.0, btype="lowpass", fs=sr, output="sos")
        low = signal.sosfiltfilt(sos_low, mono)
        p_int = int(round(pref))
        bins = []
        min_low = 0.0
        for s in range(max(0, p_int - 4), min(p_int + 12, int(len(arr) / sr))):
            ra = 20 * np.log10(np.sqrt(np.mean(mono[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rl = 20 * np.log10(np.sqrt(np.mean(low[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            bins.append(f"{s}s:{ra:.0f}/{rl:.0f}")
            if p_int <= s <= p_int + 8:
                min_low = min(min_low, rl)

        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        # Start clip 11s before prefix end so we hear the FULL unbroken Pre-Chorus 1 -> 4-beat break -> whisper -> Chorus 1!
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(0.0, pref - 11.5):.2f}", "-i", str(out_wav),
             "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        rows.append({
            "runId": rid, "batch": tag, "wav": str(out_wav), "auditionMp3": str(aud_mp3),
            "prefixStartOrigSec": round(68.00 + a, 3), "prefixDurSec": pref,
            "minLowPostPrefDb": round(min_low, 1), "allLow1s": bins,
        })
        print(f"    -> minLow[post]={min_low:5.1f} dB | {' '.join(bins)}", flush=True)
    return rows


def main() -> None:
    t0 = time.time()
    v = validate_yue2_style_prompt(STYLE_V68_H1B)
    assert v["safeForYue2"], f"Prompt unsafe: {v}"

    rA = run_batch("A_from_s9302", S9302_TOK, 12.00, 29.60, [
        ("v68_h1bA_s9401_cfg124", 9401, 1.24),
        ("v68_h1bA_s9402_cfg126", 9402, 1.26),
        ("v68_h1bA_s9403_cfg128", 9403, 1.28),
    ])
    rB = run_batch("B_from_s9303", S9303_TOK, 16.00, 35.92, [
        ("v68_h1bB_s9411_cfg124", 9411, 1.24),
        ("v68_h1bB_s9412_cfg126", 9412, 1.26),
        ("v68_h1bB_s9413_cfg128", 9413, 1.28),
    ])

    (OUT_DIR / "v68_hop1b_summary.json").write_text(json.dumps({"batchA": rA, "batchB": rB, "elapsedSec": round(time.time() - t0, 1)}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nALL 6 v1-Rev6.8 HOP 1B CANDIDATES COMPLETE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
