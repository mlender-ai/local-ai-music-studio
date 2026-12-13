#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.5 — 100% UNIFIED, ZERO-COLLISION FULL-SECTION CONTINUATION ARCS.

Addresses ALL 3 musical requests from user listening of v1-Rev6.4 without cramming micro-splices:
  1. Unified Arc 1 (`Pre-Chorus 1 [EXACT 2절 drumless-whisper vibe!] -> seamless "ああ〜" -> FULL 5-line Chorus 1 -> clean resolve`):
       - Anchored on `s7402[81.80..97.52s]` + `h2a_hush_s8502[18.68..21.00s]` (`18.04s` exact 4-beat clean guitar break).
       - Explicitly directs the EXACT `h2b_tight_s8605` drumless intimate whisper feel for `こわれてしまってもいいよ、このままで`,
         followed by a breathless half-second pause and a 100% SEAMLESS `"ああ〜"` into the COMPLETE 5-line explosive Chorus 1
         (ZERO splice anywhere near Pre-Chorus 1 or `"ああ〜"`!) resolving cleanly into `s7501`'s beloved Interlude + Verse 2.
  2. Unified Arc 2 (`h2b_tight_s8605[15.60..32.00s]` -> FULL Chorus 2 -> FULL 4-line Bridge -> GENEROUS 2-bar Lingering Afterglow + BIG Rising Drum Fill -> Solo Launch!):
       - Continues DIRECTLY from the user-approved 2절 Pre-Chorus & seamless `"ああ〜 すべてが煙のように散るだけなのか"`
         (`h2b_tight_s8605_cfg126_tokens.csv[15.60..32.00s]`, ZERO splice around `"ああ〜"` -> 0% collision!).
       - Completes Chorus 2 Lines 2-5 -> full 4-line Bridge -> extra-spacious, aching, lingering `確かにここにあったと〜 言えますように〜〜〜`
         -> 2 FULL UNHURRIED BARS of warm glowing reverb guitar & bass afterglow (ZERO -19 dB drop, ZERO 0.1s rush!)
         -> big rising tom/snare drum fill launching straight into `s7604`'s beloved 51s electric guitar solo + 14s console fade-out!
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
H2B_WIN_TOKENS = STAGEB_DIR / "hop2b_tight_pre2_to_ch2/h2b_tight_s8605_cfg126_tokens.csv"

OUT_ROOT = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev65_Unified"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/rev65_unified")
OUT_ROOT.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# UNIFIED ARC 1: 1절 Pre-Chorus (EXACT 2절 drumless whisper vibe!) -> FULL Chorus 1 -> Clean Resolve
# ---------------------------------------------------------------------------
STYLE_ARC1 = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock ballad, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "continuing seamlessly right out of the 4-beat shimmering clean guitar arpeggio break; "
    "drums and bass drop away completely leaving ONLY hushed glowing clean reverb electric guitar chords in airy space, "
    "as the exact same fragile intimate breathy Japanese female vocal whispers softly, vulnerably, and achingly, "
    "followed by a breathless half-second silent pause before erupting with a soaring emotional cry into a massive "
    "explosive full-band wall of warm Big Muff fuzz-distorted electric guitars, heavy crashing rock drums, and deep bass "
    "for the complete soaring chorus, then releasing gently into a clean ringing electric guitar chord, "
    "warm crystal-clear studio rock mix"
)

LYRICS_ARC1 = """[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
[instrumental]
[pre-chorus]
こわれてしまってもいいよ、このままで
[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
哀しくも儚い この生の果てで
めらめらと、灰になるまで
どうか眩しく 消えてゆけますように
[instrumental]
"""

ABC_ARC1 = """X:1
T:Unified Arc 1 PreChorus1 Drumless Whisper Into Complete Chorus 1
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
% NEW_bars_drumless_intimate_whisper_and_breathless_pause
V: Vocal
"Dm7"z2A2B2c2d4c2B2|"Cm7"c4B2A2"F7"G6z2|
V: Ins
Z2|
% NEW_complete_explosive_5line_Chorus1_plus_clean_resolve
V: Vocal
"Ebmaj7"d8c4B4|"Dm7"c4B2A2B4z4|
"Cm7"z2G2A2B2c4d4|"Bbmaj7"d8z4B2c2|
"Ebmaj7"d4c2B2c4B2A2|"Dm7"B4A2G2F4z4|
"Cm7"z2G2A2B2"F7"c4B2A2|"Bbmaj7"B8z4c2d2|
"Ebmaj7"d4c2B2"F7"c6B2|"Bbmaj7"B16|
"Ebmaj7"z16|"Dm7"z16|
V: Ins
E2B2e2g2b4e4|D2A2d2f2a4d4|
C2G2c2e2g4c4|B,2F2B2d2f4B4|
E2B2e2g2b4e4|D2A2d2f2a4d4|
C2G2c2e2g4F2A2|B,2F2B2d2f4B4|
E2B2e2g2F2c2f2a2|B,2F2B2d2f8|
E2B2g2f2e4d4|D2A2f2e2d4c4|
"""

# ---------------------------------------------------------------------------
# UNIFIED ARC 2: Direct Continuation From `h2b_tight_s8605[15.60..32.00s]`
# -> Complete Chorus 2 -> Complete 4-Line Bridge -> Generous 2-Bar Lingering Afterglow + BIG Rising Drum Fill -> Solo Launch!
# ---------------------------------------------------------------------------
STYLE_ARC2 = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock ballad, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 77 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "continuing seamlessly right inside the massive explosive fuzz-distorted rock Chorus 2 with the exact same soaring "
    "emotional Japanese female vocal and rich analog band; "
    "completing the huge passionate chorus, then stripping gently down into a hushed intimate glowing clean-guitar "
    "arpeggio confession Bridge where the final line '確かにここにあったと 言えますように' is sung slowly, achingly, "
    "and deeply lingeringly with trembling vibrato; "
    "followed by two full unhurried spacious bars of warm glowing sustained shoegaze electric guitar chords, "
    "deep warm bass resonance, and shimmering reverb afterglow letting the emotion breathe deeply, "
    "then building with a powerful dramatic rising live tom-and-snare drum fill crescendo into an explosive "
    "weeping psychedelic distorted electric guitar solo, warm crystal-clear studio rock mix"
)

LYRICS_ARC2 = """[pre-chorus]
飲み込まれてもいいよ、このままで
[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
哀しくも儚い この生の果てで
めらめらと、灰になるまで
どうか眩しく 消えてゆけますように
[bridge]
砕けたかけらさえ 光を放っているよ
刹那に咲いては散る 火花のように
とんぼを追いかけた あの夏の記憶のように
確かにここにあったと
言えますように
[instrumental]
"""

ABC_ARC2 = """X:1
T:Unified Arc 2 Complete Chorus 2 + Bridge + Generous Lingering Afterglow + Drum Fill Into Solo
M:4/4
L:1/16
Q:1/4=77
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_5p25bars_h2b_s8605_15p60_to_32p00s
V: Vocal
"Ebmaj7"z16|"Dm7"z2A2B2c2d4c2B2|"Cm7"c4B2A2"F7"G6z2|
"Ebmaj7"d8c4B4|"Dm7"c4B2A2B4z4|
V: Ins
E2B2g2f2e4d4|Z2|E2B2e2g2b4e4|D2A2d2f2a4d4|
% NEW_Chorus2_lines2to5
V: Vocal
"Cm7"z2G2A2B2c4d4|"Bbmaj7"d8z4B2c2|
"Ebmaj7"d4c2B2c4B2A2|"Dm7"B4A2G2F4z4|
"Cm7"z2G2A2B2"F7"c4B2A2|"Bbmaj7"B8z4c2d2|
"Ebmaj7"d4c2B2"F7"c6B2|"Bbmaj7"B16|
V: Ins
C2G2c2e2g4c4|B,2F2B2d2f4B4|
E2B2e2g2b4e4|D2A2d2f2a4d4|
C2G2c2e2g4F2A2|B,2F2B2d2f4B4|
E2B2e2g2F2c2f2a2|B,2F2B2d2f8|
% NEW_clean_breath_into_4line_Bridge_with_generous_lingering_final_line
V: Vocal
"Ebmaj7"z16|
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z4G2A2B4c2d2|"Bbmaj7"d8z4B2c2|
"Ebmaj7"d4c2B2c4B2A2|"Dm7"B4A2G2F4z4|
"Cm7"z4d4c4B4|"Dm7"c4B4A4z4|
"Cm7"z2G2A2B2"F7"c6B2|"Bbmaj7"B16|
V: Ins
E2B2g2f2e4d4|
Z6|
C2G2e2d2c4z4|D2A2f2e2d4z4|
C2G2e2d2c4F2A2|B,2F2B2d2f8|
% NEW_2bars_warm_glowing_afterglow_plus_big_drum_fill_and_solo_launch
V: Vocal
"Ebmaj7"z16|"Dm7"z16|"Cm7"z8"F7"z8|"Ebmaj7"z16|"Dm7"z16|
V: Ins
E2B2g2f2e4d4|D2A2f2e2d4c4|C2G2e2d2F2c2f2a2|d12f2g2|a8f4d4|
"""


def run_batch(
    name: str,
    tok_csv: str,
    pref_dur: float,
    style: str,
    lyrics: str,
    abc: str,
    jobs: list[tuple[str, int, float, float]],
    slice_plan: list[tuple[str, float, float]],
) -> list[dict]:
    v = validate_yue2_style_prompt(style)
    assert v["safeForYue2"], f"Prompt unsafe for {name}: {v}"
    out_dir = OUT_ROOT / name
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for rid, seed, cfg, dur in jobs:
        out_wav = out_dir / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=out_dir,
                style=style,
                lyrics=lyrics,
                abc=abc,
                cot="off",
                duration_sec=dur,
                lm_seed=seed,
                seed=seed + 1000,
                steps=28,
                cfg_scale=cfg,
                source_tokens_csv=tok_csv,
                source_start_sec=0.0,
                source_end_sec=pref_dur,
                parent_run_id=name,
                parent_wav_for_exact_prefix=None,
                timeout_sec=900,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] dur={sf.info(str(out_wav)).duration:.2f}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s", flush=True)

        info = sf.info(str(out_wav))
        slices = []
        for stag, ss, ln in slice_plan:
            mp3 = AUD_DIR / f"{rid}_{stag}.mp3"
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-t", f"{ln:.2f}",
                 "-i", str(out_wav), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(mp3)],
                check=True,
            )
            slices.append(str(mp3))
        rows.append({
            "runId": rid,
            "wav": str(out_wav),
            "tokensCsv": str(out_dir / f"{rid}_tokens.csv"),
            "prefixDurSec": pref_dur,
            "durationSec": round(info.duration, 3),
            "auditionSlices": slices,
        })
    return rows


def main() -> None:
    t0 = time.time()
    tok_s1 = S1_TOKENS.read_text(encoding="utf-8").strip()
    tok_h2a = H2A_TOKENS.read_text(encoding="utf-8").strip()
    head_s1, _, _, _ = trim_semantic_tokens_for_range(tok_s1, source_start_sec=81.80, source_end_sec=97.52)
    brk_h2a, _, _, _ = trim_semantic_tokens_for_range(tok_h2a, source_start_sec=18.68, source_end_sec=21.00)
    comb1 = [x for x in head_s1.split(",") if x] + [x for x in brk_h2a.split(",") if x]
    ctx1 = ",".join(comb1)
    pref1 = round(len(comb1) / 25.0, 3)

    print(f"\n=== UNIFIED ARC 1 (1절 2절-vibe Drumless Whisper -> Complete Chorus 1) pref={pref1}s ===", flush=True)
    r1 = run_batch(
        "arc1_pre1_whisper_full_ch1",
        ctx1, pref1, STYLE_ARC1, LYRICS_ARC1, ABC_ARC1,
        jobs=[
            ("arc1_s8901_cfg122", 8901, 1.22, 58.0),
            ("arc1_s8902_cfg125", 8902, 1.25, 58.0),
            ("arc1_s8903_cfg127", 8903, 1.27, 58.0),
        ],
        slice_plan=[
            ("p1_pre1_to_ch1", 12.0, 26.0),
            ("p2_ch1_to_resolve", 34.0, 24.0),
        ],
    )

    tok_h2b = H2B_WIN_TOKENS.read_text(encoding="utf-8").strip()
    ctx2, a2, b2, n2 = trim_semantic_tokens_for_range(tok_h2b, source_start_sec=15.60, source_end_sec=32.00)
    pref2 = round(b2 - a2, 3)
    print(f"\n=== UNIFIED ARC 2 (Direct from h2b_s8605 -> Complete Ch2 + Bridge + 2-Bar Afterglow + Drum Fill) [{a2}..{b2}s] pref={pref2}s ===", flush=True)
    r2 = run_batch(
        "arc2_ch2_bridge_afterglow_fill",
        ctx2, pref2, STYLE_ARC2, LYRICS_ARC2, ABC_ARC2,
        jobs=[
            ("arc2_s8911_cfg122", 8911, 1.22, 92.0),
            ("arc2_s8912_cfg125", 8912, 1.25, 92.0),
            ("arc2_s8913_cfg127", 8913, 1.27, 92.0),
        ],
        slice_plan=[
            ("p1_pre2_ch2", 5.0, 38.0),
            ("p2_bridge_afterglow_fill", 40.0, 52.0),
        ],
    )

    summary = {"arc1": r1, "arc2": r2, "elapsedSec": round(time.time() - t0, 1)}
    (OUT_ROOT / "v1rev65_unified_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nALL 6 UNIFIED ARCS COMPLETE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
