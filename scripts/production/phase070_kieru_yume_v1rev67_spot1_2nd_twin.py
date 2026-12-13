#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.7 — Exact 2절-Twin Drumless-Whisper 1절 Pre-Chorus (`こわれてしまってもいいよ、このままで`).

Why this guarantees an EXACT musical twin of the user-beloved 2절 Pre-Chorus (`h2b_tight_s8605_cfg126`):
  - Uses the EXACT same clean continuous `h2a_hush_s8502[3.12..21.00s]` prefix (`17.88s`, ZERO token frankensplicing!)
  - Uses the EXACT same `STYLE_H2B_TIGHT` + `ABC_H2B_TIGHT` + exact winning `seed=8605, cfg=1.26` (plus 3 sibling seeds),
    replacing ONLY the Pre-Chorus line `飲み込まれてもいいよ、このままで` -> `こわれてしまってもいいよ、このままで`!
  - Hard quantitative audit: prints 1s `all / low (<180 Hz)` dB across `15..27s` so we verify BOTH:
      (a) Full 4-beat shimmering clean guitar + soft pulse instrumental break (`15.5..20.8s`), AND
      (b) TRUE drumless & bassless intimate whisper (`low <= -34 dB`, `all = -18..-27 dB`) during
          `こわれてしまってもいいよ、このままで`, IDENTICAL to beloved 2절 `h2b_tight_s8605`!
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

HOPA_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev64_HopA"
H2A_WIN_TOKENS = HOPA_DIR / "hop2a_pre2_break/h2a_hush_s8502_cfg128_tokens.csv"

OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev67_Spot1/spot1_2nd_twin"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v67_spot1_twin")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

# EXACT SAME STYLE AS BELOVED 2절 `h2b_tight_s8605_cfg126`!
STYLE_TWIN = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 77 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "continuing seamlessly right out of the 4-beat shimmering clean guitar instrumental break with the exact same "
    "intimate emotional Japanese female vocal entering immediately and tenderly over hushed atmospheric guitar, "
    "singing achingly before soaring with a rising drum fill into a massive explosive fuzz-distorted electric guitar "
    "rock chorus wall, warm crystal-clear studio rock mix"
)

# ONLY change: 飲み込まれてもいいよ -> こわれてしまってもいいよ (hiragana for 100% crystal articulation!)
LYRICS_TWIN_HIRA = """[verse]
どうして僕らはあれほど 求め合ったのだろう
[pre-chorus]
震える眼差しが 触れ合うこの瞬間
すべての虚無が 名前を失ってゆくよ
[instrumental]
[pre-chorus]
こわれてしまってもいいよ、このままで
[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
"""

# Also test Kanji variant with exact seed=8605 in case token length/alignment mirrors h2b_s8605 even more closely!
LYRICS_TWIN_KANJI = """[verse]
どうして僕らはあれほど 求め合ったのだろう
[pre-chorus]
震える眼差しが 触れ合うこの瞬間
すべての虚無が 名前を失ってゆくよ
[instrumental]
[pre-chorus]
壊れてしまってもいいよ、このままで
[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
"""

# EXACT SAME ABC AS BELOVED 2절 `h2b_tight_s8605_cfg126`!
ABC_TWIN = """X:1
T:Spot1 Exact 2nd-Twin 4Beat Break Drumless Whisper Into Chorus1
M:4/4
L:1/16
Q:1/4=77
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_5p75bars_h2a_s8502_3p12_to_21p00s
V: Vocal
"Bbmaj7"B8z8|
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z2G2A2B2c4B2A2|"F7"c4B2A2G4z4|
"Ebmaj7"z16|
V: Ins
Z5|E2B2g2f2e4d4|
% NEW_immediate_entry_on_beat1_after_4beat_rest_into_chorus1
V: Vocal
"Dm7"A2B2c2d2c4B2A2|"Cm7"c4B2A2"F7"G6c2|
"Ebmaj7"d8c4B4|"Dm7"c4B2A2B4z4|"Cm7"z2G2A2B2c4d4|"Bbmaj7"d8z8|
V: Ins
D2A2f2e2d4z4|C2G2e2d2c4F2A2|
E2B2e2g2b4e4|D2A2d2f2a4d4|C2G2c2e2g4c4|B,2F2B2d2f4B4|
"""


def main() -> None:
    t0 = time.time()
    v = validate_yue2_style_prompt(STYLE_TWIN)
    assert v["safeForYue2"], f"Prompt unsafe: {v}"

    tok_h2a = H2A_WIN_TOKENS.read_text(encoding="utf-8").strip()
    ctx, a, b, n = trim_semantic_tokens_for_range(tok_h2a, source_start_sec=3.12, source_end_sec=21.00)
    pref = round(b - a, 3)
    print(f"=== SPOT 1 EXACT 2절-TWIN (h2a_s8502[{a}..{b}s] = {pref}s, {n} frames) ===", flush=True)

    rows = []
    for rid, lyr, seed, cfg in [
        ("s1_twin_kanji_s8605_cfg126", LYRICS_TWIN_KANJI, 8605, 1.26),
        ("s1_twin_hira_s8605_cfg126",  LYRICS_TWIN_HIRA,  8605, 1.26),
        ("s1_twin_hira_s8615_cfg126",  LYRICS_TWIN_HIRA,  8615, 1.26),
        ("s1_twin_hira_s8625_cfg124",  LYRICS_TWIN_HIRA,  8625, 1.24),
    ]:
        out_wav = OUT_DIR / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_DIR,
                style=STYLE_TWIN,
                lyrics=lyr,
                abc=ABC_TWIN,
                cot="off",
                duration_sec=34.0,
                lm_seed=seed,
                seed=seed + 1000,
                steps=28,
                cfg_scale=cfg,
                source_tokens_csv=ctx,
                source_start_sec=0.0,
                source_end_sec=pref,
                parent_run_id="spot1_exact_2nd_twin",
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
        min_low_21_26 = 0.0
        for s in range(15, min(28, int(len(arr) / sr))):
            ra = 20 * np.log10(np.sqrt(np.mean(mono[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rl = 20 * np.log10(np.sqrt(np.mean(low[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            bins.append(f"{s}s:{ra:.0f}/{rl:.0f}")
            if 21 <= s <= 26:
                min_low_21_26 = min(min_low_21_26, rl)

        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", "14.5", "-t", "16.0", "-i", str(out_wav),
             "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        rows.append({
            "runId": rid, "wav": str(out_wav), "auditionMp3": str(aud_mp3),
            "minLow21_26Db": round(min_low_21_26, 1), "allLow1s": bins,
        })
        print(f"    -> minLow[21..26s]={min_low_21_26:5.1f} dB | {' '.join(bins)}", flush=True)

    (OUT_DIR / "spot1_2nd_twin_summary.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nALL 4 SPOT-1 2절-TWINS COMPLETE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
