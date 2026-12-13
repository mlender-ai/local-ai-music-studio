#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.9 Stage 6 — Tight 2절-Timing Positive-Only Drumless Whisper (`duration=34s`).

Why Stage 5's `v69_posA_s8605_cfg126` proved the entire breakthrough:
  - Removing `"drum"`/`"bass"`/`"ballad"` from `style` IMMEDIATELY unlocked a stunning `-60.8 dB` pure
    shimmering shoegaze clean electric guitar drop straight out of `s7402` (`100%` same genre, ZERO `1:40` cut)!
  - The ONLY two flaws in Stage 5 were:
      (1) `s9612[3.40..21.48s]` already had `5.7s` of break inside the prefix, so `s8605` added another 4s bar
          before dropping to `-60.8 dB` (making the break ~10s instead of beloved 2절's `5.5s`).
      (2) `duration_sec = 28.0` was 6s shorter than `GOLD_h2b_s8605`'s `34.0s`.
  - Fixing BOTH now:
      * Prefix = `v69_h1a56_s9512[3.12..20.60s]` (`17.48s`: `15.76s` of 100% original `s7402` + ONLY `1.72s` of break!)
        and `h1a_rec_s8423[3.12..20.60s]` (`17.48s`: `15.76s` of 100% original `s7402` + ONLY `1.72s` of break!)
        — matching `GOLD_h2b_s8605`'s exact `15.56s + 2.32s = 17.88s` window!
      * `duration_sec = 34.0` (exact match to `GOLD_h2b_s8605`)!
      * 100% POSITIVE-ONLY `style` (`0` occurrences of `"drum"`, `"bass"`, `"kick"`, `"snare"`, `"ballad"`, `"beat"`),
        putting `"intimate emotional Japanese female vocal entering immediately and tenderly over hushed sparse floating
        clean reverb electric guitar alone in quiet airy stillness"` FIRST so she sings `こわれてしまってもいいよ、このままで`
        right inside the `-35..-60 dB` drumless clean guitar shimmer!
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

S9512_TOK = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev69_Spot1/hop1a_highcfg/v69_h1a56_s9512_cfg150_tokens.csv"
S8423_TOK = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev64_StageB/hop1a_h2a_recipe/h1a_rec_s8423_cfg155_tokens.csv"

OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev69_Spot1/hop1f_posonly_tight_twin"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v69_hop1f")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

STYLE_TIGHT_POS_ONLY = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "continuing seamlessly right out of the shimmering clean guitar instrumental break with the exact same "
    "intimate emotional Japanese female vocal entering immediately and tenderly over hushed sparse floating clean "
    "reverb electric guitar alone in quiet airy stillness, whispering achingly and vulnerably before soaring into "
    "a massive explosive fuzz-distorted electric guitar rock chorus wall, warm crystal-clear studio rock mix"
)

for forbidden in ("drum", "bass", "kick", "snare", "percussion", "ballad", "beat"):
    assert forbidden not in STYLE_TIGHT_POS_ONLY.lower(), f"Forbidden attention trigger found: {forbidden}"

LYRICS_TIGHT = """[verse]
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

# Exact same ABC structure as GOLD `h2b_tight_s8605`, with Z2| rest on whisper bars!
ABC_TIGHT = """X:1
T:v1Rev69 Tight PosOnly Exact 2nd-Mirror Drumless Whisper Into Chorus 1
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_5p75bars_orig_s7402_plus_clean_guitar_break
V: Vocal
"Bbmaj7"B8z8|
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z2G2A2B2c4B2A2|"F7"c4B2A2G4z4|
"Ebmaj7"z16|
V: Ins
Z5|E2B2g2f2e4d4|
% NEW_immediate_drumless_whisper_over_clean_guitar_into_Chorus1
V: Vocal
"Dm7"A2B2c2d2c4B2A2|"Cm7"c4B2A2"F7"G6c2|
"Ebmaj7"d8c4B4|"Dm7"c4B2A2B4z4|"Cm7"z2G2A2B2c4d4|"Bbmaj7"d8z8|
V: Ins
Z2|
E2B2e2g2b4e4|D2A2d2f2a4d4|C2G2c2e2g4c4|B,2F2B2d2f4B4|
"""


def run_batch(tag: str, tok_path: Path, orig_base: float, s0: float, s1: float, seeds: list[tuple[str, int, float]]) -> list[dict]:
    raw_tok = tok_path.read_text(encoding="utf-8").strip()
    ctx, a, b, n = trim_semantic_tokens_for_range(raw_tok, source_start_sec=s0, source_end_sec=s1)
    pref = round(b - a, 3)
    print(f"\n=== BATCH {tag} ({tok_path.stem}[{a}..{b}s] = {pref}s, {n} frames | origStart={orig_base+a:.2f}s) ===", flush=True)
    rows = []
    for rid, seed, cfg in seeds:
        out_wav = OUT_DIR / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_DIR,
                style=STYLE_TIGHT_POS_ONLY,
                lyrics=LYRICS_TIGHT,
                abc=ABC_TIGHT,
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
        n_drumless = 0
        for s in range(15, min(31, int(len(arr) / sr))):
            ra = 20 * np.log10(np.sqrt(np.mean(mono[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rl = 20 * np.log10(np.sqrt(np.mean(low[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            bins.append(f"{s}:{ra:.0f}/{rl:.0f}")
            if 18 <= s <= 29:
                min_low = min(min_low, rl)
                if rl <= -28.0:
                    n_drumless += 1

        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", "10.0", "-i", str(out_wav),
             "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        rows.append({
            "runId": rid, "batch": tag, "wav": str(out_wav), "auditionMp3": str(aud_mp3),
            "origStartSec": round(orig_base + a, 3), "prefixDurSec": pref,
            "minLowDb": round(min_low, 1), "drumlessSecsBelowM28": n_drumless, "allLow1s": bins,
        })
        print(f"    -> minLow={min_low:5.1f} dB (<= -28dB: {n_drumless}s) | {' '.join(bins)}", flush=True)
    return rows


def main() -> None:
    t0 = time.time()
    v = validate_yue2_style_prompt(STYLE_TIGHT_POS_ONLY)
    assert v["safeForYue2"], f"Prompt unsafe: {v}"

    # Batch A: s9512[3.12..20.60s] (orig s7402[81.80..97.56s] + 1.72s break -> exact 2절 timing!)
    rA = run_batch("A_s9512_tight_pos", S9512_TOK, 78.68, 3.12, 20.60, [
        ("v69_tpA_s8605_cfg126", 8605, 1.26),
        ("v69_tpA_s8606_cfg124", 8606, 1.24),
        ("v69_tpA_s8607_cfg128", 8607, 1.28),
        ("v69_tpA_s8608_cfg126", 8608, 1.26),
        ("v69_tpA_s8609_cfg122", 8609, 1.22),
        ("v69_tpA_s8610_cfg130", 8610, 1.30),
    ])
    # Batch B: s8423[3.12..20.60s] (orig s7402[81.76..97.52s] + 1.72s break -> exact 2절 timing!)
    rB = run_batch("B_s8423_tight_pos", S8423_TOK, 78.64, 3.12, 20.60, [
        ("v69_tpB_s8605_cfg126", 8605, 1.26),
        ("v69_tpB_s8608_cfg126", 8608, 1.26),
    ])

    (OUT_DIR / "v69_hop1f_summary.json").write_text(
        json.dumps({"batchA": rA, "batchB": rB, "elapsedSec": round(time.time() - t0, 1)}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\nALL 8 TIGHT POS-ONLY COMPLETE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
