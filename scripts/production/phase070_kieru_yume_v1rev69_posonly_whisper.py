#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.9 Stage 5 — 100% POSITIVE-ONLY Drumless Whisper (ZERO 'drum'/'bass'/'ballad' words!).

Crucial negative-prompt-trap discovery:
  - Every single one of our 26 failed runs (`v69_hop1b/1c/1d`) contained `"drums and bass stop/drop out"` in `style`!
    Just like Phase 07's `"zero violin"` trap, mentioning `"drums"` and `"bass"` in YuE2's `style` attention triggers
    drums and bass (`-18..-22 dB`) across 100% of seeds!
  - By contrast, beloved 2절 (`GOLD_h2b_s8605`, `low=-50 dB`!) and `s8615` (`low=-40.8 dB`!) NEVER mentioned
    `"drums and bass"` once — only positive `"tenderly over hushed atmospheric guitar"`!
  - Here we combine ALL 3 winning principles simultaneously:
      (1) 100% ORIGINAL `s7402` Pre-Chorus 1 inside prefix (`s9612[3.40..21.48s]` & `s8423[3.40..21.48s]`)
          -> ZERO genre change, entry seam hidden 5–8s BEFORE `1:40` inside identical `s7402` audio -> ZERO `1:40` cut!
      (2) Prefix ends EXACTLY on frame 536 (`21.48s`), inside the `-42 dB` silent full-band stop!
      (3) 100% POSITIVE-ONLY `style` prompt with **0 occurrences** of `"drum"`, `"bass"`, `"kick"`, `"snare"`, `"ballad"`
          — naming ONLY `"solo clean reverb electric guitar and fragile breathy Japanese female whisper vocal alone in quiet stillness"`!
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

OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev69_Spot1/hop1e_posonly_whisper"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v69_hop1e")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

# ZERO occurrences of "drum", "bass", "kick", "snare", "percussion", "ballad", "beat"!
STYLE_POS_ONLY = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "continuing seamlessly from the quiet shimmering clean electric guitar stillness into an ultra-intimate "
    "solo clean reverb electric guitar and fragile hushed breathy Japanese female whisper vocal alone in airy quiet space, "
    "delicate ringing clean guitar chords and tender vulnerable whispering voice, warm crystal-clear studio mix"
)

for forbidden in ("drum", "bass", "kick", "snare", "percussion", "ballad", "beat"):
    assert forbidden not in STYLE_POS_ONLY.lower(), f"Forbidden attention trigger found: {forbidden}"

LYRICS_POS_ONLY = """[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
[instrumental]
[pre-chorus]
こわれてしまってもいいよ、このままで
[chorus]
ああ、すべてが煙のように散るだけなのか
"""

ABC_POS_ONLY = """X:1
T:v1Rev69 PosOnly Solo Clean Guitar Whisper Into Original Chorus 1
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_ends_frame_536_21p48s_silent_stop
V: Vocal
"Bbmaj7"B8z8|
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z2G2A2B2c4B2A2|"F7"c4B2A2G4z4|
"Ebmaj7"z16|
V: Ins
Z5|E2B2g2f2e4d4|
% NEW_SOLO_CLEAN_GUITAR_WHISPER_ONLY
V: Vocal
"Dm7"z2A2B2c2d4c2B2|"Cm7"c4B2A2"F7"G6z2|
"Ebmaj7"d8c4B4|"Dm7"c4B2A2B4z4|
V: Ins
Z2|
E2B2e2g2b4e4|D2A2d2f2a4d4|
"""


def run_batch(tag: str, tok_path: Path, orig_base: float, s0: float, s1: float, seeds: list[tuple[str, int, float]]) -> list[dict]:
    raw_tok = tok_path.read_text(encoding="utf-8").strip()
    ctx, a, b, n = trim_semantic_tokens_for_range(raw_tok, source_start_sec=s0, source_end_sec=s1)
    pref = round(b - a, 3)
    print(f"\n=== BATCH {tag} ({tok_path.stem}[{a}..{b}s] = {pref}s, {n} frames | origStart={orig_base+a:.2f}s) ===", flush=True)
    rows = []
    for rid, seed, cfg in seeds:
        out_wav = OUT_DIR / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_DIR,
                style=STYLE_POS_ONLY,
                lyrics=LYRICS_POS_ONLY,
                abc=ABC_POS_ONLY,
                cot="off",
                duration_sec=28.0,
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
        n_drumless = 0
        for s in range(max(0, p_int - 3), min(p_int + 10, int(len(arr) / sr))):
            ra = 20 * np.log10(np.sqrt(np.mean(mono[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rl = 20 * np.log10(np.sqrt(np.mean(low[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            bins.append(f"{s}:{ra:.0f}/{rl:.0f}")
            if p_int <= s <= p_int + 8:
                min_low = min(min_low, rl)
                if rl <= -30.0:
                    n_drumless += 1

        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", "9.5", "-i", str(out_wav),
             "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        rows.append({
            "runId": rid, "batch": tag, "wav": str(out_wav), "auditionMp3": str(aud_mp3),
            "origStartSec": round(orig_base + a, 3), "prefixDurSec": pref,
            "minLowPostDb": round(min_low, 1), "drumlessSecs": n_drumless, "allLow1s": bins,
        })
        print(f"    -> minLow={min_low:5.1f} dB (drumlessSecs={n_drumless}) | {' '.join(bins)}", flush=True)
    return rows


def main() -> None:
    t0 = time.time()
    v = validate_yue2_style_prompt(STYLE_POS_ONLY)
    assert v["safeForYue2"], f"Prompt unsafe: {v}"

    rA = run_batch("A_s9612_posonly", S9612_TOK, 81.80, 3.40, 21.48, [
        ("v69_posA_s8605_cfg126", 8605, 1.26),
        ("v69_posA_s8615_cfg126", 8615, 1.26),
        ("v69_posA_s9901_cfg134", 9901, 1.34),
        ("v69_posA_s9902_cfg145", 9902, 1.45),
    ])
    rB = run_batch("B_s8423_posonly", S8423_TOK, 78.64, 3.40, 21.48, [
        ("v69_posB_s8605_cfg126", 8605, 1.26),
        ("v69_posB_s8615_cfg126", 8615, 1.26),
        ("v69_posB_s9911_cfg134", 9911, 1.34),
        ("v69_posB_s9912_cfg145", 9912, 1.45),
    ])

    (OUT_DIR / "v69_hop1e_summary.json").write_text(
        json.dumps({"batchA": rA, "batchB": rB, "elapsedSec": round(time.time() - t0, 1)}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\nALL 8 POSITIVE-ONLY WHISPER COMPLETE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
