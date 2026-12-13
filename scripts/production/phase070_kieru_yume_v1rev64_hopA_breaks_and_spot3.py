#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.4 Stage A — True Pure-Instrumental 4-Beat Native Breaks (Hop 1A & 2A) + Warm Zero-Drop Spot 3.

Why Stage A (pure `[instrumental]` with ZERO lyrics after the pause) is essential:
  - Earlier single-pass runs with `[instrumental]` followed immediately by `[pre-chorus]` lyrics caused YuE2
    to skip the 4-beat pause and sing immediately (`s8101`, `s8102`).
  - By ending `LYRICS` at the final word before the rest (`深く沈むのか` / `名前を失ってゆくよ`) followed ONLY
    by `[instrumental]`, YuE2 lets the vocal phrase & ringing guitars decay 100% NATURALLY (ZERO chew!) and
    natively composes a real, dramatic 4-beat musical arrangement shift (drums pull back to shimmering clean
    reverb electric guitar arpeggio + warm bass sustain / tension swell — NOT a flat repeated verse loop!).
  - Then Stage B (`Hop 1B` & `Hop 2B`) continues natively from the best 4-beat break into
    `壊れてしまってもいいよ、このままで` / `飲み込まれてもいいよ、このままで` -> original Chorus 1 / Chorus 2!
  - Also generates 2 fresh continuous-warmth Spot 3 Bridge takes (`s8301`, `s8302`, NO -19 dB drop!) to compare
    directly with already-clean `s7952`.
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
S1_TOKENS = REV_DIR / "01_stage1_tight_clean_from_s7101/kieru_v1rev_s1_B_cfg125_s7402_tokens.csv"
S2_TOKENS = REV_DIR / "02_stage2_interlude_v2_huge_ch2_bridge/kieru_v1rev_s2_A_cfg120_s7501_tokens.csv"

OUT_ROOT = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev64_HopA"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/rev64_hopA")
OUT_ROOT.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# HOP 1A: Spot 1 Pre-Chorus 1 Pure-Instrumental 4-Beat Dramatic Break
# Prefix: s7402[78.56..97.44s] = 18.88s (ends right at "深く沈むのか"!)
# ---------------------------------------------------------------------------
STYLE_H1A_HUSH = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "pure instrumental suspension bar immediately following the vocal phrase; "
    "the beat pulls back dramatically into breathless atmospheric space with shimmering clean reverb electric guitar arpeggio, "
    "luminous open ringing chord resonance, warm sustained bass pedal tone, and gentle cymbal shimmer swell, "
    "building hushed emotional tension and anticipation in pure instrumental silence of vocals, warm crystal-clear studio rock mix"
)

STYLE_H1A_SWELL = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "pure instrumental dramatic tension break immediately following the vocal phrase; "
    "drums drop out to a single ringing open guitar chord and deep warm bass sustain, then rise with a gentle shimmering "
    "cymbal wash and sparse expressive electric guitar arpeggio melody, pure instrumental transition, warm crystal-clear studio rock mix"
)

LYRICS_H1A = """[verse]
どうして消えゆく夢ばかり 追いかけてしまうのだろう
[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
[instrumental]
"""

ABC_H1A = """X:1
T:Hop1A PreChorus1 4Beat Dramatic Instrumental Break
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_6bars_s7402_78p56_to_97p44s
V: Vocal
"Cm7"z2G2A2B2c4B2A2|"Bbmaj7"B8z8|
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z2G2A2B2c4B2A2|"F7"c4B2A2G4z4|
V: Ins
Z6|
% NEW_2bars_pure_instrumental_shimmering_guitar_suspension_and_swell
V: Vocal
"Ebmaj7"z16|"F7"z16|
V: Ins
E2B2g2f2e4d4|F2c2a2g2f4c4|
"""

# ---------------------------------------------------------------------------
# HOP 2A: Spot 2 Pre-Chorus 2 Pure-Instrumental 4-Beat Dramatic Break (ZERO CHEW!)
# Prefix: s7501[61.20..79.88s] = 18.68s (ends right at "名前を失ってゆくよ"!)
# ---------------------------------------------------------------------------
STYLE_H2A_HUSH = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal inspired, 77 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "pure instrumental dramatic break immediately following the vocal phrase; "
    "letting the final vocal echo and ringing guitars sustain organically as drums pull back into spacious "
    "shimmering clean reverb electric guitar arpeggio, warm sustained bass note, and glowing ride cymbal shimmer, "
    "creating breathless emotional anticipation in pure instrumental space, warm crystal-clear studio rock mix"
)

STYLE_H2A_SWELL = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal inspired, 77 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "pure instrumental dramatic tension break immediately following the vocal phrase; "
    "letting the ringing shoegaze guitars and reverb tail breathe organically into a spacious 4-beat band drop "
    "with luminous clean electric guitar chord sustain, warm bass swell, and subtle cymbal crescendo, "
    "pure instrumental transition, warm crystal-clear studio rock mix"
)

LYRICS_H2A = """[verse]
結局なにも残らないと 知っていながら
どうして僕らはあれほど 求め合ったのだろう
[pre-chorus]
震える眼差しが 触れ合うこの瞬間
すべての虚無が 名前を失ってゆくよ
[instrumental]
"""

ABC_H2A = """X:1
T:Hop2A PreChorus2 4Beat Dramatic Instrumental Break
M:4/4
L:1/16
Q:1/4=77
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_6bars_s7501_61p20_to_79p88s
V: Vocal
"Cm7"z2G2A2B2c4B2A2|"Bbmaj7"B8z8|
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z2G2A2B2c4B2A2|"F7"c4B2A2G4z4|
V: Ins
Z6|
% NEW_2bars_pure_instrumental_shimmering_guitar_suspension_and_swell
V: Vocal
"Ebmaj7"z16|"F7"z16|
V: Ins
E2B2g2f2e4d4|F2c2a2g2f4c4|
"""

# ---------------------------------------------------------------------------
# SPOT 3: Final Bridge Line -> Continuous Warmth Lingering Into Solo (ZERO volume drop!)
# Prefix: s7501[115.55..133.55s] = 18.00s
# ---------------------------------------------------------------------------
STYLE_S3_WARM = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock ballad, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 77 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "continuing seamlessly from the emotional confession bridge with the exact same expressive Japanese female vocal; "
    "singing the final line slowly, soaring and achingly lingering with long warm vibrato while the full band "
    "sustains lush glowing reverb electric guitars, warm rich bass, and continuous steady shimmering cymbals at full balanced studio volume, "
    "maintaining unbroken musical warmth and seamless rising drum pickup momentum into an expressive wailing psychedelic electric guitar solo, "
    "warm crystal-clear studio rock mix"
)

LYRICS_S3 = """[bridge]
砕けたかけらさえ 光を放っているよ
刹那に咲いては散る 火花のように
とんぼを追いかけた あの夏の記憶のように
確かにここにあったと
言えますように
[instrumental]
"""

ABC_S3 = """X:1
T:Spot3 Lingering Bridge Continuous Warmth Into Solo
M:4/4
L:1/16
Q:1/4=77
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_6bars_s7501_115p55_to_133p55s
V: Vocal
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|"Cm7"z4G2A2B4c2d2|"Bbmaj7"d8z4B2c2|
"Ebmaj7"d4c2B2c4B2A2|"Dm7"B4A2G2F4z4|
V: Ins
Z6|
% NEW_lingering_vocal_with_FULL_CONTINUOUS_BAND_WARMTH_into_solo
V: Vocal
"Ebmaj7"z4d4c4B4|"Dm7"c4B4A4z4|"Cm7"z2G2A2B2"F7"c6B2|"Bbmaj7"B16|"Ebmaj7"z16|
V: Ins
E2B2g2f2e4d4|D2A2f2e2d4c4|C2G2e2d2c4F2A2|B,2F2d2c2B2F2d2f2|E2B2e2g2b6g2|
"""


def run_batch(
    spot_name: str,
    tok_csv: str,
    pref_dur: float,
    jobs: list[tuple[str, str, str, str, int, float, float]],
) -> list[dict]:
    spot_dir = OUT_ROOT / spot_name
    spot_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for rid, style, lyrics, abc, seed, cfg, dur in jobs:
        v = validate_yue2_style_prompt(style)
        assert v["safeForYue2"], f"Prompt unsafe for {rid}: {v}"
        out_wav = spot_dir / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=spot_dir,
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
                parent_run_id=spot_name,
                parent_wav_for_exact_prefix=None,
                timeout_sec=600,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] dur={sf.info(str(out_wav)).duration:.2f}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s", flush=True)

        arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
        post = arr[int(round(pref_dur * sr)) :]
        rms_half = []
        for k in range(0, min(28, int(len(post) / (0.5 * sr)))):
            seg = post[int(k * 0.5 * sr) : int((k + 1) * 0.5 * sr)]
            rms_half.append(round(float(20 * np.log10(np.sqrt(np.mean(seg ** 2) + 1e-12))), 1))

        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(0.0, pref_dur - 4.0):.2f}",
             "-i", str(out_wav), "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        results.append({
            "runId": rid,
            "wav": str(out_wav),
            "tokensCsv": str(spot_dir / f"{rid}_tokens.csv"),
            "auditionMp3": str(aud_mp3),
            "prefixDurSec": pref_dur,
            "durationSec": round(len(arr) / float(sr), 3),
            "postPrefixRmsHalfSecDb": rms_half,
        })
        print(f"    -> RMS 0.5s bins post-prefix: {rms_half[:14]}", flush=True)
    return results


def main() -> None:
    t0 = time.time()
    tok_s1 = S1_TOKENS.read_text(encoding="utf-8").strip()
    tok_s2 = S2_TOKENS.read_text(encoding="utf-8").strip()

    ctx1, a1, b1, n1 = trim_semantic_tokens_for_range(tok_s1, source_start_sec=78.56, source_end_sec=97.44)
    p1 = round(b1 - a1, 3)
    print(f"\n=== HOP 1A (Spot 1 Pure-Inst 4-Beat Break) Prefix [{a1}..{b1}s] = {p1}s ({n1} frames) ===", flush=True)
    r1 = run_batch("hop1a_pre1_break", ctx1, p1, [
        ("h1a_hush_s8401_cfg122",  STYLE_H1A_HUSH,  LYRICS_H1A, ABC_H1A, 8401, 1.22, 26.0),
        ("h1a_hush_s8402_cfg128",  STYLE_H1A_HUSH,  LYRICS_H1A, ABC_H1A, 8402, 1.28, 26.0),
        ("h1a_swell_s8403_cfg125", STYLE_H1A_SWELL, LYRICS_H1A, ABC_H1A, 8403, 1.25, 26.0),
    ])

    ctx2, a2, b2, n2 = trim_semantic_tokens_for_range(tok_s2, source_start_sec=61.20, source_end_sec=79.88)
    p2 = round(b2 - a2, 3)
    print(f"\n=== HOP 2A (Spot 2 Pure-Inst 4-Beat Break) Prefix [{a2}..{b2}s] = {p2}s ({n2} frames) ===", flush=True)
    r2 = run_batch("hop2a_pre2_break", ctx2, p2, [
        ("h2a_hush_s8501_cfg122",  STYLE_H2A_HUSH,  LYRICS_H2A, ABC_H2A, 8501, 1.22, 26.0),
        ("h2a_hush_s8502_cfg128",  STYLE_H2A_HUSH,  LYRICS_H2A, ABC_H2A, 8502, 1.28, 26.0),
        ("h2a_swell_s8503_cfg125", STYLE_H2A_SWELL, LYRICS_H2A, ABC_H2A, 8503, 1.25, 26.0),
    ])

    ctx3, a3, b3, n3 = trim_semantic_tokens_for_range(tok_s2, source_start_sec=115.55, source_end_sec=133.55)
    p3 = round(b3 - a3, 3)
    print(f"\n=== SPOT 3 (Bridge Warm Lingering, Zero Volume Drop) Prefix [{a3}..{b3}s] = {p3}s ({n3} frames) ===", flush=True)
    r3 = run_batch("spot3_bridge_warm", ctx3, p3, [
        ("s3_warm_linger_s8301_cfg122", STYLE_S3_WARM, LYRICS_S3, ABC_S3, 8301, 1.22, 32.0),
        ("s3_warm_linger_s8302_cfg126", STYLE_S3_WARM, LYRICS_S3, ABC_S3, 8302, 1.26, 32.0),
    ])

    summary = {"hop1a": r1, "hop2a": r2, "spot3": r3, "elapsedSec": round(time.time() - t0, 1)}
    (OUT_ROOT / "v1rev64_hopA_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nALL 8 HOP-A & SPOT-3 CANDIDATES COMPLETE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
