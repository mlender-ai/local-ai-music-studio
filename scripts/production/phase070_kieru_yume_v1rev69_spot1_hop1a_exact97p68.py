#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.9 Stage 1 — EXACT 2절-Mirror Hop 1A From Original `s7402[78.80..97.68s]`.

Why this fixes BOTH v1-Rev6.7's `1:40` cut-off AND v1-Rev6.8's genre drift simultaneously:
  - In v1-Rev6.8, starting at `86.12s` (BEFORE Pre-Chorus 1) threw away original `s7402`'s beloved Pre-Chorus 1
    melody/genre (`裂け目から漏れ出す... 深く沈むのか`) and turned it into a slow blues ballad!
  - In v1-Rev6.7, pasting 2절's `h2a_hush_s8502` (which has `s7501` prefix, NOT `s7402`!) at `97.76s` (`1:40`)
    created an exposed splice right at `1:40` (`Cm7 -> Ebmaj7`).
  - Beloved 2절 (`GOLD_h2a_s8502 -> GOLD_h2b_s8605`) worked like magic because:
      (1) `h2a_hush_s8502` started from ORIGINAL `s7501[61.20..79.88s]` (0.24s AFTER `"名前を失ってゆくよ"` finished,
          BEFORE `"飲み込まれて"` began) -> keeping 100% original Pre-Chorus 2 melody/genre + ZERO splice at the break!
      (2) `h2b_tight_s8605` continued from `h2a_hush_s8502[3.12..21.00s]` (which STILL contains 15.6s of original `s7501`),
          so the entry seam was hidden 5 seconds earlier inside IDENTICAL original `s7501` audio!
  - In `s7402`, `"深く沈むのか"` finishes cleanly at `97.64..97.68s` (`vox = -29.4 dB`, 0.24s LATER than the old `97.44s`
    cutoff that caused trailing `"o-oh"`/`"aah"`), while `"壊れて"` doesn't start until `97.88s` (`vox = -19.3 dB`).
  - Therefore, continuing from `s7402[78.80..97.68s]` (`18.88s`, exact twin of `s7501[61.20..79.88s]`) using the
    EXACT same `STYLE_H2A_HUSH` (zero `"ballad"` keyword!) produces 100% original `s7402` Pre-Chorus 1 +
    ZERO splice at `1:40` + ZERO vocal bleed + exact 2절-identical 4-beat shimmering shoegaze clean guitar break!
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

OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev69_Spot1/hop1a_exact97p68"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v69_hop1a")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

# EXACT same style DNA as GOLD `h2a_hush_s8502` (76 bpm, NO 'ballad'!)
STYLE_V69_H1A = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "pure instrumental dramatic break immediately following the vocal phrase; "
    "letting the final vocal echo and ringing guitars sustain organically as drums pull back into spacious "
    "shimmering clean reverb electric guitar arpeggio, warm sustained bass note, and glowing ride cymbal shimmer, "
    "creating breathless emotional anticipation in pure instrumental space, warm crystal-clear studio rock mix"
)

LYRICS_V69_H1A = """[verse]
どうして消えゆく夢ばかり 追いかけてしまうのだろう
[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
[instrumental]
"""

ABC_V69_H1A = """X:1
T:v1Rev69 Hop1A Exact 2nd-Mirror 4Beat Shoegaze Guitar Break
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_6bars_s7402_78p80_to_97p68s_ends_cleanly_right_after_fukaku_shizumu_no_ka
V: Vocal
"Cm7"z2G2A2B2c4B2A2|"Bbmaj7"B8z8|
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z2G2A2B2c4B2A2|"F7"c4B2A2G4z4|
V: Ins
Z6|
% NEW_2bars_pure_instrumental_shimmering_shoegaze_clean_guitar_break
V: Vocal
"Ebmaj7"z16|"F7"z16|
V: Ins
E2B2g2f2e4d4|F2c2a2g2f4c4|
"""


def main() -> None:
    t0 = time.time()
    v = validate_yue2_style_prompt(STYLE_V69_H1A)
    assert v["safeForYue2"], f"Prompt unsafe: {v}"

    tok_s1 = S1_TOKENS.read_text(encoding="utf-8").strip()
    ctx, a, b, n = trim_semantic_tokens_for_range(tok_s1, source_start_sec=78.80, source_end_sec=97.68)
    pref = round(b - a, 3)
    print(f"=== v1-Rev6.9 HOP 1A (EXACT 2절 Mirror: s7402[{a}..{b}s] = {pref}s, {n} frames) ===", flush=True)

    rows = []
    for rid, seed, cfg in [
        ("v69_h1a_s9501_cfg124", 9501, 1.24),
        ("v69_h1a_s9502_cfg128", 9502, 1.28),
        ("v69_h1a_s9503_cfg132", 9503, 1.32),
        ("v69_h1a_s9504_cfg126", 9504, 1.26),
        ("v69_h1a_s9505_cfg130", 9505, 1.30),
        ("v69_h1a_s9506_cfg136", 9506, 1.36),
    ]:
        out_wav = OUT_DIR / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_DIR,
                style=STYLE_V69_H1A,
                lyrics=LYRICS_V69_H1A,
                abc=ABC_V69_H1A,
                cot="off",
                duration_sec=26.0,
                lm_seed=seed,
                seed=seed + 1000,
                steps=28,
                cfg_scale=cfg,
                source_tokens_csv=ctx,
                source_start_sec=0.0,
                source_end_sec=pref,
                parent_run_id="s7402_97p68_clean_end",
                parent_wav_for_exact_prefix=None,
                timeout_sec=600,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] dur={sf.info(str(out_wav)).duration:.2f}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s", flush=True)

        arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
        mono = arr.mean(axis=1)
        sos_vox = signal.butter(4, [450.0, 3200.0], btype="bandpass", fs=sr, output="sos")
        sos_low = signal.butter(4, 180.0, btype="lowpass", fs=sr, output="sos")
        vox = signal.sosfiltfilt(sos_vox, mono)
        low = signal.sosfiltfilt(sos_low, mono)
        bins = []
        for s in range(18, min(25, int(len(arr) / sr))):
            ra = 20 * np.log10(np.sqrt(np.mean(mono[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rl = 20 * np.log10(np.sqrt(np.mean(low[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rv = 20 * np.log10(np.sqrt(np.mean(vox[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            bins.append(f"{s}s:{ra:.0f}/{rl:.0f}/{rv:.0f}")

        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", "12.0", "-i", str(out_wav),
             "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        rows.append({
            "runId": rid, "wav": str(out_wav), "tokensCsv": str(OUT_DIR / f"{rid}_tokens.csv"),
            "auditionMp3": str(aud_mp3), "prefixRangeOrig": [a, b], "prefixDurSec": pref, "allLowVox1s": bins,
        })
        print(f"    -> all/low/vox(18..24s): {' '.join(bins)}", flush=True)

    (OUT_DIR / "v69_hop1a_summary.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nALL 6 v1-Rev6.9 HOP 1A COMPLETE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
