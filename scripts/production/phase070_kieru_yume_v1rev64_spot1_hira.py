#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.4 — Spot 1 (`ctx_B` winner recipe) with explicit hiragana `こわれてしまってもいいよ、このままで`.

`s1_cleanB_shimmer_s8804_cfg126` nailed the exact 4-beat shimmering clean guitar break + rising drum fill +
dramatic breath + Chorus 1 explosion, with only the first `"こ"` of `"壊れて"` slightly masked by the snare hit.
Running 3 more seeds (`s8805`, `s8806`, `s8807`, ~2 min total) with explicit hiragana `こわれてしまってもいいよ、このままで`
to get 100% crystal-clear pronunciation on every syllable!
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.continuity.continuation import trim_semantic_tokens_for_range
from engine.production_intelligence import run_yue2_native_generation, validate_yue2_style_prompt

REV_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev"
HOPA_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev64_HopA"
STAGEB_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev64_StageB"

S1_TOKENS = REV_DIR / "01_stage1_tight_clean_from_s7101/kieru_v1rev_s1_B_cfg125_s7402_tokens.csv"
H2A_TOKENS = HOPA_DIR / "hop2a_pre2_break/h2a_hush_s8502_cfg128_tokens.csv"
OUT_DIR = STAGEB_DIR / "spot1_clean_token_break"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/rev64_spot1_clean")

STYLE_S1_MAGIC = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "continuing seamlessly right out of the 4-beat shimmering clean guitar instrumental break with the exact same "
    "intimate emotional Japanese female vocal entering immediately and tenderly over hushed atmospheric guitar, "
    "singing achingly and breathily with crystal-clear articulation before soaring with a rising drum fill into a massive "
    "explosive fuzz-distorted electric guitar rock chorus wall, warm crystal-clear studio rock mix"
)

LYRICS_S1_HIRA = """[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
[instrumental]
[pre-chorus]
こわれてしまってもいいよ、このままで
[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
"""

ABC_S1_MAGIC = """X:1
T:Spot1 Clean 4Beat Break Entry Into Chorus1 (Clear Hiragana)
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_5p75bars_s7402_plus_3beat_clean_guitar_break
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
    v = validate_yue2_style_prompt(STYLE_S1_MAGIC)
    assert v["safeForYue2"], f"Prompt unsafe: {v}"

    tok_s1 = S1_TOKENS.read_text(encoding="utf-8").strip()
    tok_h2a = H2A_TOKENS.read_text(encoding="utf-8").strip()
    head_s1, _, _, _ = trim_semantic_tokens_for_range(tok_s1, source_start_sec=81.80, source_end_sec=97.52)
    brk_h2a, _, _, _ = trim_semantic_tokens_for_range(tok_h2a, source_start_sec=18.68, source_end_sec=21.00)
    comb = [x for x in head_s1.split(",") if x] + [x for x in brk_h2a.split(",") if x]
    ctx_B = ",".join(comb)
    pref_B = round(len(comb) / 25.0, 3)

    rows = []
    for rid, seed, cfg in [
        ("s1_cleanB_hira_s8805_cfg124", 8805, 1.24),
        ("s1_cleanB_hira_s8806_cfg126", 8806, 1.26),
        ("s1_cleanB_hira_s8807_cfg128", 8807, 1.28),
    ]:
        out_wav = OUT_DIR / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_DIR,
                style=STYLE_S1_MAGIC,
                lyrics=LYRICS_S1_HIRA,
                abc=ABC_S1_MAGIC,
                cot="off",
                duration_sec=34.0,
                lm_seed=seed,
                seed=seed + 1000,
                steps=28,
                cfg_scale=cfg,
                source_tokens_csv=ctx_B,
                source_start_sec=0.0,
                source_end_sec=pref_B,
                parent_run_id="s7402_clean_token_break_hira",
                parent_wav_for_exact_prefix=None,
                timeout_sec=600,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] pref={pref_B}s dur={sf.info(str(out_wav)).duration:.2f}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s", flush=True)

        arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
        post = arr[int(round(pref_B * sr)) :]
        rms_1s = [round(float(20 * np.log10(np.sqrt(np.mean(post[s * sr : (s + 1) * sr] ** 2) + 1e-12))), 1)
                  for s in range(0, min(15, int(len(post) / sr)))]
        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(0.0, pref_B - 7.0):.2f}",
             "-i", str(out_wav), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        rows.append({"runId": rid, "wav": str(out_wav), "auditionMp3": str(aud_mp3), "prefixDurSec": pref_B, "rms1s": rms_1s})
        print(f"    -> RMS 1s post-prefix: {rms_1s}", flush=True)

    (OUT_DIR / "spot1_hira_summary.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"DONE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
