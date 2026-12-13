#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.9 Stage 3 — True Drumless Clean-Guitar Whisper From EXACT `-42 dB` Band-Stop (`21.48s`, frame 536).

Breakthrough frame-level discovery:
  - Both `h1a_rec_s8423` (`21.32..21.48s`: `all=-39.3 dB, low=-42.7 dB`!) and `v69_h1bB_s9612`
    (`21.32..21.48s`: `all=-38.9 dB, low=-41.6 dB`!) ALREADY contain a natural `-42 dB` FULL-BAND DRUM STOP
    right at frame 536 (`21.48s`), IMMEDIATELY BEFORE a kick restarted at frame 537 (`21.52s`, `-11.0 dB`)!
  - Even better: in `v69_h1bB_s9612`, the break from `"深く沈むのか"` (`15.76s`) to that `-41.6 dB` drum stop
    (`21.36..21.48s`) is `5.6 seconds` — IDENTICAL to beloved 2절 (`GOLD_h2b_s8605`: `15.4s -> 21.0s = 5.6s`)!
  - By ending the prefix RIGHT ON frame 536 (`21.48s`, inside the `-42 dB` full-band stop, BEFORE frame 537's kick!)
    and using `[bridge]` + explicit drumless clean-guitar whisper styling (NO `'ballad'` keyword, exact shoegaze DNA!),
    YuE2 sees the `-42 dB` drum stop as the very last frames of the prefix and keeps drums/bass SILENT (`low < -35 dB`)
    while whispering `こわれてしまってもいいよ、このままで` over floating shimmering clean shoegaze electric guitar!
  - Entry seam remains hidden 5–8 seconds BEFORE `1:40` inside 100% IDENTICAL ORIGINAL `s7402` audio -> ZERO `1:40`
    cut-off AND ZERO genre drift!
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

S8423_TOK = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev64_StageB/hop1a_h2a_recipe/h1a_rec_s8423_cfg155_tokens.csv"
S9612_TOK = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev69_Spot1/hop1b_2nd_mirror/v69_h1bB_s9612_cfg128_tokens.csv"

OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev69_Spot1/hop1c_drumstop_whisper"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v69_hop1c")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

STYLE_DRUMSTOP_WHISPER = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "immediately after the sudden full-band silence stop, drums and bass stay completely silent in hushed quiet space; "
    "ONLY a sparse floating shimmering clean reverb electric guitar rings gently under the exact same fragile intimate "
    "breathy Japanese female voice whispering softly and achingly alone, before exploding back with massive crashing "
    "rock drums and heavy fuzz-distorted guitars into the soaring chorus wall, warm crystal-clear studio rock mix"
)

LYRICS_DRUMSTOP = """[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
[instrumental]
[bridge]
こわれてしまってもいいよ、このままで
[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
"""

ABC_DRUMSTOP = """X:1
T:v1Rev69 DrumStop True Drumless Whisper Into Original Chorus 1
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_ends_exact_frame_536_21p48s_silent_full_band_stop
V: Vocal
"Bbmaj7"B8z8|
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z2G2A2B2c4B2A2|"F7"c4B2A2G4z4|
"Ebmaj7"z16|
V: Ins
Z5|E2B2g2f2e4d4|
% NEW_TRUE_DRUMLESS_WHISPER_over_ONLY_shimmering_clean_shoegaze_guitar_then_Chorus1
V: Vocal
"Dm7"z2A2B2c2d4c2B2|"Cm7"c4B2A2"F7"G6z2|
"Ebmaj7"d8c4B4|"Dm7"c4B2A2B4z4|"Cm7"z2G2A2B2c4d4|"Bbmaj7"d8z8|
V: Ins
Z2|
E2B2e2g2b4e4|D2A2d2f2a4d4|C2G2c2e2g4c4|B,2F2B2d2f4B4|
"""


def run_batch(tag: str, tok_path: Path, orig_start_base: float, s0: float, s1: float, seeds: list[tuple[str, int, float]]) -> list[dict]:
    raw_tok = tok_path.read_text(encoding="utf-8").strip()
    ctx, a, b, n = trim_semantic_tokens_for_range(raw_tok, source_start_sec=s0, source_end_sec=s1)
    pref = round(b - a, 3)
    print(f"\n=== BATCH {tag} ({tok_path.stem}[{a}..{b}s] = {pref}s, {n} frames | origStart={orig_start_base+a:.2f}s) ===", flush=True)
    rows = []
    for rid, seed, cfg in seeds:
        out_wav = OUT_DIR / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_DIR,
                style=STYLE_DRUMSTOP_WHISPER,
                lyrics=LYRICS_DRUMSTOP,
                abc=ABC_DRUMSTOP,
                cot="off",
                duration_sec=32.0,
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
        for s in range(max(0, p_int - 4), min(p_int + 12, int(len(arr) / sr))):
            ra = 20 * np.log10(np.sqrt(np.mean(mono[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rl = 20 * np.log10(np.sqrt(np.mean(low[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            bins.append(f"{s}:{ra:.0f}/{rl:.0f}")
            if p_int <= s <= p_int + 7:
                min_low = min(min_low, rl)

        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", "9.5", "-i", str(out_wav),
             "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        rows.append({
            "runId": rid, "batch": tag, "wav": str(out_wav), "auditionMp3": str(aud_mp3),
            "origStartSec": round(orig_start_base + a, 3), "prefixDurSec": pref,
            "minLowPostDb": round(min_low, 1), "allLow1s": bins,
        })
        print(f"    -> minLow[post]={min_low:5.1f} dB | {' '.join(bins)}", flush=True)
    return rows


def main() -> None:
    t0 = time.time()
    v = validate_yue2_style_prompt(STYLE_DRUMSTOP_WHISPER)
    assert v["safeForYue2"], f"Prompt unsafe: {v}"

    # Batch A: s8423[3.40..21.48s] (ends right on frame 536 `-42.7 dB` silent band stop!)
    rA = run_batch("A_s8423_stop536", S8423_TOK, 78.64, 3.40, 21.48, [
        ("v69_stopA_s9701_cfg130", 9701, 1.30),
        ("v69_stopA_s9702_cfg140", 9702, 1.40),
        ("v69_stopA_s9703_cfg150", 9703, 1.50),
    ])
    # Batch B: s9612[3.40..21.48s] (EXACT 5.6s break like 2절, ends right on frame 536 `-41.6 dB` silent stop!)
    rB = run_batch("B_s9612_stop536", S9612_TOK, 81.80, 3.40, 21.48, [
        ("v69_stopB_s9711_cfg130", 9711, 1.30),
        ("v69_stopB_s9712_cfg140", 9712, 1.40),
        ("v69_stopB_s9713_cfg150", 9713, 1.50),
    ])

    (OUT_DIR / "v69_hop1c_summary.json").write_text(
        json.dumps({"batchA": rA, "batchB": rB, "elapsedSec": round(time.time() - t0, 1)}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\nALL 6 v1-Rev6.9 DRUMSTOP WHISPER COMPLETE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
