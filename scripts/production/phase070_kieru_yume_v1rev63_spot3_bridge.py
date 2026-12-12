#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.3 Spot 3 — Deeply Lingering Final Bridge Line (`確かにここにあったと 言えますように`).

Slices `s7501` semantic tokens to `[115.55..133.55s]` (`18.00s` = Bridge Lines 1-3 complete, ending right inside
the `-43.3 dB` clean breath after `"あの夏の記憶のように"`!) and generates 3 low-CFG slow, heartfelt, lingering
endings (`14s` generated = ~4.5 slow bars) where the exact same fragile `s7501` vocalist holds `"言えますように〜〜〜"`
with warm vibrato and deep clean-guitar reverb afterglow before connecting into the 100% uncut 51s `s7604` Solo!
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.continuity.continuation import trim_semantic_tokens_for_range
from engine.production_intelligence import run_yue2_native_generation, validate_yue2_style_prompt

REV_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev"
S2_TOKENS = REV_DIR / "02_stage2_interlude_v2_huge_ch2_bridge/kieru_v1rev_s2_A_cfg120_s7501_tokens.csv"
OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev63_3Spots/spot3_bridge_lingering"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/rev63_candidates")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

STYLE_SPOT3 = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock ballad, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 77 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "continuing seamlessly from the hushed confession bridge with the exact same fragile intimate breathy Japanese female vocal "
    "singing the final line slowly, unhurriedly, and achingly tenderly, "
    "holding and stretching the final sustained syllable with delicate trembling vibrato and long glowing cathedral reverb afterglow "
    "as drums drop away leaving luminous clean reverb electric guitar arpeggio and spacious breathy resonance, "
    "warm crystal-clear studio rock ballad mix"
)

LYRICS_SPOT3 = """[bridge]
砕けたかけらさえ 光を放っているよ
刹那に咲いては散る 火花のように
とんぼを追いかけた あの夏の記憶のように
確かにここにあったと
言えますように
"""

# 6 prefix bars (18.0s) + 4.5 slow lingering bars (`"Ebmaj7"` -> `"Dm7"` -> `"Cm7" "F7"` -> LONG `"Bbmaj7"B16|B8z8|`)!
ABC_SPOT3 = """X:1
T:Spot3 Lingering Bridge Ending
M:4/4
L:1/16
Q:1/4=77
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_6bars_s7501_115p55_to_133p55s
V: Vocal
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|"Cm7"z4G2A2B4c2d2|"Bbmaj7"d8z4B2c2|
V: Ins
Z4|
V: Vocal
"Ebmaj7"d4c2B2c4B2A2|"Dm7"B4A2G2F4z4|
V: Ins
Z2|
% NEW_slow_lingering_afterglow_final_line
V: Vocal
"Ebmaj7"z4d4c4B4|"Dm7"c4B4A4z4|"Cm7"z2G2A2B2"F7"c6B2|"Bbmaj7"B16|"Bbmaj7"B8z8|
V: Ins
Z3|B,2F2A2Fd3A2F4|B,2F2A2Fd3A2F4|
"""


def main() -> None:
    t0 = time.time()
    v = validate_yue2_style_prompt(STYLE_SPOT3)
    assert v["safeForYue2"], f"Prompt failed: {v}"

    tok_s2 = S2_TOKENS.read_text(encoding="utf-8").strip()
    ctx3, a3, b3, n3 = trim_semantic_tokens_for_range(tok_s2, source_start_sec=115.55, source_end_sec=133.55)
    pref_dur = round(b3 - a3, 3)
    print(f"Spot 3 Prefix: [{a3}..{b3}s] = {pref_dur}s ({n3} frames)", flush=True)

    results = []
    for seed, cfg in [(7951, 1.18), (7952, 1.22), (7953, 1.26)]:
        rid = f"spot3_lingering_s{seed}_cfg{int(cfg*100)}"
        out_wav = OUT_DIR / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_DIR,
                style=STYLE_SPOT3,
                lyrics=LYRICS_SPOT3,
                abc=ABC_SPOT3,
                cot="off",
                duration_sec=33.0,
                lm_seed=seed,
                seed=seed + 1000,
                steps=28,
                cfg_scale=cfg,
                source_tokens_csv=ctx3,
                source_start_sec=0.0,
                source_end_sec=pref_dur,
                parent_run_id="s7501_bridge_lines1to3",
                parent_wav_for_exact_prefix=None,
                timeout_sec=600,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] dur={sf.info(str(out_wav)).duration:.2f}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s", flush=True)
        info = sf.info(str(out_wav))
        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(0.0, pref_dur - 5.0):.2f}",
             "-i", str(out_wav), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        results.append({"runId": rid, "wav": str(out_wav), "auditionMp3": str(aud_mp3), "durationSec": round(info.duration, 3), "prefixDurSec": pref_dur})

    (OUT_DIR / "spot3_summary.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"SPOT 3 DONE in {time.time()-t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
