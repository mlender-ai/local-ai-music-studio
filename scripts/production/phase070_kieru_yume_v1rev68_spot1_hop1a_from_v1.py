#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.8 Stage 1 — ZERO-SPLICE Pre-Chorus 1 + 4-Beat Break From End of Verse 1 (`s7402[68.00..86.12s]`).

Why starting at `86.12s` (the `-44.3 dB` pure instrumental breath right after Verse 1, 15 full seconds BEFORE `1:40`)
eliminates the `1:40` cut-off 100% permanently:
  - Previously, ANY splice at `1:40` (`97.52s` or `97.76s`) cut right across `s7402`'s `"深く沈むのか"` (`Cm7`) into
    a different take (`Ebmaj7`), causing an unmistakable `"툭 끊김"` right at `1:40`.
  - By continuing 100% natively from `s7402[68.00..86.12s]` (end of Verse 1, `vox = -44.3 dB`), the prefix join is
    hidden 15 seconds earlier (`phase_lock_join`), and YuE2 sings `裂け目から漏れ出す 微かな息遣い` -> `この夜はなぜ
    こんなにも深く沈むのか` knowing from Beat 1 that `[instrumental]` follows — producing a 100% unbroken, ZERO-SPLICE
    phrase resolution straight into a 4-beat shimmering clean guitar + soft warm pulse break (exact twin of 2절 `h2a_hush_s8502`)!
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

OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev68_Spot1/hop1a_from_v1"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v68_hop1a")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

STYLE_V68_H1A = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "continuing seamlessly right out of Verse 1 with the exact same intimate emotional Japanese female vocal; "
    "singing the two pre-chorus lines slowly and achingly as drums and bass gently build, "
    "then letting the final word '深く沈むのか' finish and resolve completely into a spacious pure instrumental "
    "4-beat dramatic break with shimmering clean reverb electric guitar arpeggio, warm sustained bass pulse, "
    "and soft steady ride cymbal shimmer with complete silence of vocals, warm crystal-clear studio rock mix"
)

LYRICS_V68_H1A = """[verse]
とんぼが消えてゆく いつの間にかそんな時代が来たんだ
どうして消えゆく夢ばかり 追いかけてしまうのだろう
[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
[instrumental]
"""

ABC_V68_H1A = """X:1
T:v1Rev68 Zero-Splice PreChorus1 Lines 1-2 Into Pure Instrumental 4-Beat Break
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_6bars_s7402_68p00_to_86p12s_end_of_verse1
V: Vocal
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|"Cm7"z2G2A2B2c4B2A2|"Bbmaj7"B8z8|
"Cm7"z2G2A2B2c4B2A2|"Bbmaj7"B8z8|
V: Ins
Z6|
% NEW_PreChorus1_Lines1to2_followed_immediately_by_2bars_pure_instrumental_4beat_break
V: Vocal
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z2G2A2B2c4B2A2|"F7"c4B2A2G4z4|
"Ebmaj7"z16|"F7"z16|
V: Ins
Z4|
E2B2g2f2e4d4|F2c2a2g2f4c4|
"""


def main() -> None:
    t0 = time.time()
    v = validate_yue2_style_prompt(STYLE_V68_H1A)
    assert v["safeForYue2"], f"Prompt unsafe: {v}"

    tok_s1 = S1_TOKENS.read_text(encoding="utf-8").strip()
    ctx, a, b, n = trim_semantic_tokens_for_range(tok_s1, source_start_sec=68.00, source_end_sec=86.12)
    pref = round(b - a, 3)
    print(f"=== v1-Rev6.8 HOP 1A (s7402[{a}..{b}s] = {pref}s, {n} frames -> ZERO SPLICE AT 1:40!) ===", flush=True)

    rows = []
    for rid, seed, cfg in [
        ("v68_h1a_s9301_cfg124", 9301, 1.24),
        ("v68_h1a_s9302_cfg128", 9302, 1.28),
        ("v68_h1a_s9303_cfg132", 9303, 1.32),
        ("v68_h1a_s9304_cfg136", 9304, 1.36),
    ]:
        out_wav = OUT_DIR / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_DIR,
                style=STYLE_V68_H1A,
                lyrics=LYRICS_V68_H1A,
                abc=ABC_V68_H1A,
                cot="off",
                duration_sec=36.0,
                lm_seed=seed,
                seed=seed + 1000,
                steps=28,
                cfg_scale=cfg,
                source_tokens_csv=ctx,
                source_start_sec=0.0,
                source_end_sec=pref,
                parent_run_id="s7402_v1_end_86p12",
                parent_wav_for_exact_prefix=None,
                timeout_sec=600,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] dur={sf.info(str(out_wav)).duration:.2f}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s", flush=True)

        arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
        mono = arr.mean(axis=1)
        sos_vox = signal.butter(4, [350.0, 3200.0], btype="bandpass", fs=sr, output="sos")
        vox = signal.sosfiltfilt(sos_vox, mono)
        bins = []
        for s in range(24, min(36, int(len(arr) / sr))):
            ra = 20 * np.log10(np.sqrt(np.mean(mono[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rv = 20 * np.log10(np.sqrt(np.mean(vox[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            bins.append(f"{s}s:{ra:.0f}/{rv:.0f}")

        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", "16.0", "-i", str(out_wav),
             "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        rows.append({"runId": rid, "wav": str(out_wav), "tokensCsv": str(OUT_DIR / f"{rid}_tokens.csv"), "auditionMp3": str(aud_mp3), "allVox1s": bins})
        print(f"    -> all/vox(24..35s): {' '.join(bins)}", flush=True)

    (OUT_DIR / "v68_hop1a_summary.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nALL 4 v1-Rev6.8 HOP 1A COMPLETE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
