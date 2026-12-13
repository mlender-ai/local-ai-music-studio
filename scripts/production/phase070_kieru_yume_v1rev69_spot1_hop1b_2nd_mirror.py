#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.9 Stage 2 — EXACT 2절-Mirror `Hop 1B` (100% Original `s7402` Pre-1 + 4-Beat Break + Drumless Clean-Guitar Whisper).

Exact structural twin of beloved 2절 (`GOLD_h2b_s8605`):
  - Prefix contains ~15.7s of 100% ORIGINAL `s7402` (`裂け目から漏れ出す 微かな息遣い この夜はなぜ こんなにも深く沈むのか`)
    PLUS the first ~3 beats of the pure native shoegaze clean guitar break (`h1a_rec_s8423` / `v69_h1a56_s9512`):
      * ZERO genre drift (Pre-Chorus 1 Lines 1–2 are 100% untouched original `s7402`!)
      * ZERO splice at `1:40` (entry seam is hidden 5 seconds earlier inside IDENTICAL original `s7402` audio!)
  - Uses `GOLD_h2b_s8605`'s EXACT shoegaze-rock style DNA (NO `'ballad'` keyword!) + explicit drum/bass drop on
    `こわれてしまってもいいよ、このままで` (hiragana for crisp pronunciation) + `V: Ins` rest (`Z2|`) across the
    whisper bars, aiming for `GOLD_h2b_s8605`'s exact `low <180 Hz = -33..-50 dB` pure clean shimmering guitar whisper!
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

S8423_TOK = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev64_StageB/hop1a_h2a_recipe/h1a_rec_s8423_cfg155_tokens.csv"
S9512_TOK = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev69_Spot1/hop1a_highcfg/v69_h1a56_s9512_cfg150_tokens.csv"

OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev69_Spot1/hop1b_2nd_mirror"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v69_hop1b")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

# EXACT shoegaze DNA matching GOLD `h2b_tight_s8605` (NO 'ballad' keyword -> zero blues/genre drift!)
STYLE_V69_H1B = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "continuing seamlessly right out of the 4-beat shimmering clean guitar instrumental break; "
    "drums and bass drop out completely into hushed floating clean shimmering shoegaze electric guitar chords ONLY "
    "as the exact same fragile intimate emotional Japanese female vocal enters tenderly and whispers achingly over "
    "stripped-back airy clean guitar resonance, before exploding into a massive fuzz-distorted electric guitar rock chorus wall, "
    "warm crystal-clear studio rock mix"
)

LYRICS_V69_H1B = """[verse]
どうして消えゆく夢ばかり 追いかけてしまうのだろう
[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
[instrumental]
[pre-chorus]
こわれてしまってもいいよ、このままで
[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
"""

ABC_V69_H1B = """X:1
T:v1Rev69 Hop1B Exact 2nd-Mirror Drumless Whisper Into Chorus 1
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_5p75bars_orig_s7402_plus_4beat_shoegaze_break
V: Vocal
"Bbmaj7"B8z8|
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z2G2A2B2c4B2A2|"F7"c4B2A2G4z4|
"Ebmaj7"z16|
V: Ins
Z5|E2B2g2f2e4d4|
% NEW_DRUMLESS_WHISPER_over_pure_shimmering_clean_shoegaze_guitar_then_Chorus1
V: Vocal
"Dm7"A2B2c2d2c4B2A2|"Cm7"c4B2A2"F7"G6c2|
"Ebmaj7"d8c4B4|"Dm7"c4B2A2B4z4|"Cm7"z2G2A2B2c4d4|"Bbmaj7"d8z8|
V: Ins
Z2|
E2B2e2g2b4e4|D2A2d2f2a4d4|C2G2c2e2g4c4|B,2F2B2d2f4B4|
"""


def run_batch(tag: str, tok_path: Path, orig_start_s: float, s0: float, s1: float, seeds: list[tuple[str, int, float]]) -> list[dict]:
    raw_tok = tok_path.read_text(encoding="utf-8").strip()
    ctx, a, b, n = trim_semantic_tokens_for_range(raw_tok, source_start_sec=s0, source_end_sec=s1)
    pref = round(b - a, 3)
    print(f"\n=== BATCH {tag} ({tok_path.stem}[{a}..{b}s] = {pref}s, {n} frames | origStart={orig_start_s+a:.2f}s) ===", flush=True)
    rows = []
    for rid, seed, cfg in seeds:
        out_wav = OUT_DIR / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_DIR,
                style=STYLE_V69_H1B,
                lyrics=LYRICS_V69_H1B,
                abc=ABC_V69_H1B,
                cot="off",
                duration_sec=34.0,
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
        bins = []
        min_low = 0.0
        for s in range(15, min(30, int(len(arr) / sr))):
            ra = 20 * np.log10(np.sqrt(np.mean(mono[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rl = 20 * np.log10(np.sqrt(np.mean(low[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            bins.append(f"{s}:{ra:.0f}/{rl:.0f}")
            if 19 <= s <= 27:
                min_low = min(min_low, rl)

        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", "10.0", "-i", str(out_wav),
             "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        rows.append({
            "runId": rid, "batch": tag, "wav": str(out_wav), "auditionMp3": str(aud_mp3),
            "origStartSec": round(orig_start_s + a, 3), "prefixDurSec": pref,
            "minLow19to27Db": round(min_low, 1), "allLow1s": bins,
        })
        print(f"    -> minLow[19..27]={min_low:5.1f} dB | {' '.join(bins)}", flush=True)
    return rows


def main() -> None:
    t0 = time.time()
    v = validate_yue2_style_prompt(STYLE_V69_H1B)
    assert v["safeForYue2"], f"Prompt unsafe: {v}"

    # Batch A: from h1a_rec_s8423 (orig s7402[78.64..97.52s], so [3.12..21.20s] starts at s7402 81.76s!)
    rA = run_batch("A_from_s8423", S8423_TOK, 78.64, 3.12, 21.20, [
        ("v69_h1bA_s9601_cfg124", 9601, 1.24),
        ("v69_h1bA_s9602_cfg128", 9602, 1.28),
        ("v69_h1bA_s9603_cfg132", 9603, 1.32),
        ("v69_h1bA_s9604_cfg138", 9604, 1.38),
    ])
    # Batch B: from v69_h1a56_s9512 (orig s7402[78.68..97.56s], so [3.12..21.40s] starts at s7402 81.80s!)
    rB = run_batch("B_from_s9512", S9512_TOK, 78.68, 3.12, 21.40, [
        ("v69_h1bB_s9611_cfg124", 9611, 1.24),
        ("v69_h1bB_s9612_cfg128", 9612, 1.28),
        ("v69_h1bB_s9613_cfg132", 9613, 1.32),
        ("v69_h1bB_s9614_cfg138", 9614, 1.38),
    ])

    (OUT_DIR / "v69_hop1b_summary.json").write_text(
        json.dumps({"batchA": rA, "batchB": rB, "elapsedSec": round(time.time() - t0, 1)}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\nALL 8 v1-Rev6.9 HOP 1B COMPLETE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
