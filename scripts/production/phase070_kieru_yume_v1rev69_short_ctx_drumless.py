#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.9 Stage 4 — Short-Context Drum-Inertia Break (`5–6s` prefix) for TRUE `-40 dB` Drumless Whisper.

Why 17/17 long-prefix (`18s`) runs from `s7402` kept drums at `-18..-22 dB`:
  - `s7402` Pre-Chorus 1 has heavy rock drums (`-14 dB`) across the entire 18-second prefix, creating
    massive AR drum inertia that overrode `[bridge]` and `-42 dB` stop frames.
  - Exactly as proven in Phase 07 `AFTER HOURS v7c` (`+48.96 dB` guitar recovery via short context slicing),
    slicing the prefix to ONLY `5.5–6.0s` (ending directly on the `-42 dB` silent band stop at `21.48s`)
    breaks 18s heavy-drum inertia while keeping 100% seamless overlap with `s9612` / `s8423` (so `1:40`
    has ZERO splice and Pre-Chorus 1 remains 100% untouched original `s7402`!).
  - Batch A: `s9612[15.48..21.48s]` (`6.00s`, ends on `-41.6 dB` silent stop on `Ebmaj7`) -> 3 seeds.
  - Batch B: `s8423[16.00..21.48s]` (`5.48s`, ends on `-42.7 dB` silent stop) -> 3 seeds.
  - Batch C: `h2a_hush_s8502[16.00..21.00s]` (`5.00s` pure instrumental `Ebmaj7` guitar break from GOLD 2절,
    ZERO 2절 lyrics, matching `s9612`'s `Ebmaj7` at `20.0s` — NEVER spliced at `1:40`!) -> 3 seeds.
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

S9612_TOK = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev69_Spot1/hop1b_2nd_mirror/v69_h1bB_s9612_cfg128_tokens.csv"
S8423_TOK = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev64_StageB/hop1a_h2a_recipe/h1a_rec_s8423_cfg155_tokens.csv"
H2A_TOK   = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev64_HopA/hop2a_pre2_break/h2a_hush_s8502_cfg128_tokens.csv"

OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev69_Spot1/hop1d_short_ctx_drumless"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v69_hop1d")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

STYLE_SHORT_DRUMLESS = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "intimate hushed breakdown right before the chorus: drums and bass stop completely in quiet space, "
    "leaving ONLY sparse shimmering clean reverb electric guitar arpeggio ringing gently under a soft fragile "
    "intimate breathy Japanese female voice whispering tenderly and achingly alone, followed by a brief quiet breath "
    "before exploding with crashing rock drums and heavy fuzz guitars into the soaring chorus, warm crystal-clear studio rock mix"
)

LYRICS_SHORT = """[instrumental]
[bridge]
こわれてしまってもいいよ、このままで
[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
"""

ABC_SHORT = """X:1
T:v1Rev69 Short Context True Drumless Whisper Into Chorus 1
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_short_clean_guitar_break_ending_in_band_stop
V: Vocal
"Ebmaj7"z16|"Ebmaj7"z16|
V: Ins
E2B2g2f2e4d4|E2B2g2f2e4d4|
% NEW_TRUE_DRUMLESS_WHISPER_over_ONLY_shimmering_clean_guitar_then_Chorus1
V: Vocal
"Dm7"A2B2c2d2c4B2A2|"Cm7"c4B2A2"F7"G6c2|
"Ebmaj7"d8c4B4|"Dm7"c4B2A2B4z4|"Cm7"z2G2A2B2c4d4|"Bbmaj7"d8z8|
V: Ins
Z2|
E2B2e2g2b4e4|D2A2d2f2a4d4|C2G2c2e2g4c4|B,2F2B2d2f4B4|
"""


def run_batch(tag: str, tok_path: Path, s0: float, s1: float, seeds: list[tuple[str, int, float]]) -> list[dict]:
    raw_tok = tok_path.read_text(encoding="utf-8").strip()
    ctx, a, b, n = trim_semantic_tokens_for_range(raw_tok, source_start_sec=s0, source_end_sec=s1)
    pref = round(b - a, 3)
    print(f"\n=== BATCH {tag} ({tok_path.stem}[{a}..{b}s] = {pref}s, {n} frames) ===", flush=True)
    rows = []
    for rid, seed, cfg in seeds:
        out_wav = OUT_DIR / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_DIR,
                style=STYLE_SHORT_DRUMLESS,
                lyrics=LYRICS_SHORT,
                abc=ABC_SHORT,
                cot="off",
                duration_sec=20.0,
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
        p_int = int(round(pref))
        bins = []
        min_low = 0.0
        n_drumless_secs = 0
        for s in range(max(0, p_int - 2), min(p_int + 12, int(len(arr) / sr))):
            ra = 20 * np.log10(np.sqrt(np.mean(mono[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rl = 20 * np.log10(np.sqrt(np.mean(low[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            bins.append(f"{s}:{ra:.0f}/{rl:.0f}")
            if p_int <= s <= p_int + 8:
                min_low = min(min_low, rl)
                if rl <= -30.0:
                    n_drumless_secs += 1

        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(out_wav),
             "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        rows.append({
            "runId": rid, "batch": tag, "wav": str(out_wav), "auditionMp3": str(aud_mp3),
            "prefixDurSec": pref, "minLowPostDb": round(min_low, 1),
            "drumlessSecsBelowM30": n_drumless_secs, "allLow1s": bins,
        })
        print(f"    -> minLow={min_low:5.1f} dB (drumlessSecs={n_drumless_secs}) | {' '.join(bins)}", flush=True)
    return rows


def main() -> None:
    t0 = time.time()
    v = validate_yue2_style_prompt(STYLE_SHORT_DRUMLESS)
    assert v["safeForYue2"], f"Prompt unsafe: {v}"

    rA = run_batch("A_s9612_short6s", S9612_TOK, 15.48, 21.48, [
        ("v69_shA_s9801_cfg126", 9801, 1.26),
        ("v69_shA_s9802_cfg134", 9802, 1.34),
        ("v69_shA_s9803_cfg142", 9803, 1.42),
    ])
    rB = run_batch("B_s8423_short5p5s", S8423_TOK, 16.00, 21.48, [
        ("v69_shB_s9811_cfg126", 9811, 1.26),
        ("v69_shB_s9812_cfg134", 9812, 1.34),
        ("v69_shB_s9813_cfg142", 9813, 1.42),
    ])
    rC = run_batch("C_h2a_pureEbmaj7_5s", H2A_TOK, 16.00, 21.00, [
        ("v69_shC_s9821_cfg126", 9821, 1.26),
        ("v69_shC_s9822_cfg134", 9822, 1.34),
        ("v69_shC_s9823_cfg142", 9823, 1.42),
    ])

    (OUT_DIR / "v69_hop1d_summary.json").write_text(
        json.dumps({"batchA": rA, "batchB": rB, "batchC": rC, "elapsedSec": round(time.time() - t0, 1)}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\nALL 9 SHORT-CTX DRUMLESS COMPLETE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
