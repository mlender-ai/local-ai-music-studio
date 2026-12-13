#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.10 Stage 1 — 100% ZERO-`"なあああ"` Pure-Instrumental `Hop 1A` From Original `s7402[78.76..97.64s]`.

Why `v69_h1a56_s9512` hummed `"なああああ〜〜〜"` right after `"深く沈むのか"`:
  1. Prefix ended at `97.56s` (`vox=-26.3 dB`, `"か"` vowel still ringing), whereas `97.64s` is the exact
     quietest valley (`vox=-29.4 dB`) AFTER `"か"` finishes and BEFORE `"壊れて"` inhales (`97.80s`).
  2. `STYLE_V69_PURE_INST` still contained the word `"word"` (`"following the final word"`), which can
     bias attention toward trailing vocalizations (`"なあああ〜"` / `"おーおー"`).
  3. Here we use 100% INSTRUMENTAL-ONLY `style` (`0` occurrences of `"vocal"`, `"voice"`, `"word"`, `"phrase"`,
     `"singer"`, `"hum"`, `"sing"`, `"lyric"`!) + exact `97.64s` valley + high CFG (`1.50..1.75`) so YuE2 goes
     INSTANTLY into pure shimmering clean shoegaze electric guitar (exact twin of beloved 2절 `GOLD_h2a_s8502`!).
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

REV_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev"
S1_TOKENS = REV_DIR / "01_stage1_tight_clean_from_s7101/kieru_v1rev_s1_B_cfg125_s7402_tokens.csv"

OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev610_Spot1/hop1a_zero_naaa"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v610_hop1a")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

# ZERO occurrences of "vocal", "voice", "word", "phrase", "singer", "sing", "hum", "lyric"!
STYLE_INST_ONLY = (
    "instrumental Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "purely instrumental clean shimmering reverb electric guitar arpeggio interlude, "
    "luminous open ringing electric guitar chords, warm steady bass pulse, soft ride cymbal shimmer, "
    "spacious atmospheric studio rock instrumental transition"
)

for bad in ("vocal", "voice", "word", "phrase", "singer", "sing", "hum", "lyric"):
    assert bad not in STYLE_INST_ONLY.lower(), f"Forbidden vocal trigger in instrumental style: {bad}"

LYRICS_INST = """[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
[instrumental]
"""

ABC_INST = """X:1
T:v1Rev610 Hop1A Zero-Naaa Pure Instrumental Shoegaze Guitar Break
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_6bars_s7402_78p76_to_97p64s_exact_quiet_valley_after_ka
V: Vocal
"Cm7"z2G2A2B2c4B2A2|"Bbmaj7"B8z8|
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z2G2A2B2c4B2A2|"F7"c4B2A2G4z4|
V: Ins
Z6|
% NEW_2bars_pure_instrumental_shimmering_shoegaze_clean_guitar
V: Vocal
"Ebmaj7"z16|"F7"z16|
V: Ins
E2B2g2f2e4d4|F2c2a2g2f4c4|
"""


def main() -> None:
    t0 = time.time()
    v = validate_yue2_style_prompt(STYLE_INST_ONLY)
    assert v["safeForYue2"], f"Prompt unsafe: {v}"

    tok_s1 = S1_TOKENS.read_text(encoding="utf-8").strip()
    jobs = [
        ("v610_h1a64_s9521_cfg150", 78.76, 97.64, 9521, 1.50),
        ("v610_h1a64_s9522_cfg160", 78.76, 97.64, 9522, 1.60),
        ("v610_h1a64_s9523_cfg170", 78.76, 97.64, 9523, 1.70),
        ("v610_h1a64_s8502_cfg155", 78.76, 97.64, 8502, 1.55),
        ("v610_h1a62_s8502_cfg165", 78.74, 97.62, 8502, 1.65),
        ("v610_h1a64_s8505_cfg165", 78.76, 97.64, 8505, 1.65),
    ]

    rows = []
    for rid, s0, s1, seed, cfg in jobs:
        ctx, a, b, n = trim_semantic_tokens_for_range(tok_s1, source_start_sec=s0, source_end_sec=s1)
        pref = round(b - a, 3)
        out_wav = OUT_DIR / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_DIR,
                style=STYLE_INST_ONLY,
                lyrics=LYRICS_INST,
                abc=ABC_INST,
                cot="off",
                duration_sec=25.0,
                lm_seed=seed,
                seed=seed + 1000,
                steps=28,
                cfg_scale=cfg,
                source_tokens_csv=ctx,
                source_start_sec=0.0,
                source_end_sec=pref,
                parent_run_id=f"s7402_{s1:.2f}",
                parent_wav_for_exact_prefix=None,
                timeout_sec=600,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] orig[{a}..{b}s]={pref}s dur={sf.info(str(out_wav)).duration:.2f}s elapsed={art.elapsed_sec:.1f}s", flush=True)

        arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
        mono = arr.mean(axis=1)
        sos_vox = signal.butter(4, [450.0, 3200.0], btype="bandpass", fs=sr, output="sos")
        sos_low = signal.butter(4, 180.0, btype="lowpass", fs=sr, output="sos")
        vox = signal.sosfiltfilt(sos_vox, mono)
        low = signal.sosfiltfilt(sos_low, mono)
        bins = []
        max_vox_post = -99.0
        for s in range(18, min(24, int(len(arr) / sr))):
            ra = 20 * np.log10(np.sqrt(np.mean(mono[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rl = 20 * np.log10(np.sqrt(np.mean(low[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rv = 20 * np.log10(np.sqrt(np.mean(vox[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            bins.append(f"{s}s:{ra:.0f}/{rl:.0f}/{rv:.0f}")
            if 19 <= s <= 22:
                max_vox_post = max(max_vox_post, rv)

        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", "12.0", "-i", str(out_wav),
             "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        rows.append({
            "runId": rid, "wav": str(out_wav), "tokensCsv": str(OUT_DIR / f"{rid}_tokens.csv"),
            "auditionMp3": str(aud_mp3), "prefixRangeOrig": [a, b], "prefixDurSec": pref,
            "maxVox19to22Db": round(max_vox_post, 1), "allLowVox1s": bins,
        })
        print(f"    -> maxVox[19..22]={max_vox_post:5.1f} dB | {' '.join(bins)}", flush=True)

    (OUT_DIR / "v610_hop1a_summary.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nALL 6 v1-Rev6.10 ZERO-NAAA HOP 1A COMPLETE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
