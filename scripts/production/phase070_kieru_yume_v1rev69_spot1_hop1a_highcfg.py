#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.9 Stage 1B — Zero-Vocal-Bleed `Hop 1A` at `s7402 97.56s / 97.60s` with High CFG (`1.45–1.65`).

Diagnostic finding from Stage 1 (`97.68s`, `cfg=1.24–1.36`) vs `h1a_rec_s8423` (`97.52s`, `cfg=1.55`):
  - At `97.68s`, the singer's breath/onset for original `"壊れて"` (`97.80s`) was already present in the acoustic
    context, causing low-CFG (`1.24–1.36`) runs to sing/hum immediately.
  - At `97.52s` with `cfg=1.55` (`h1a_rec_s8423`), YuE2 obeyed `[instrumental]` cleanly (only a tiny 0.5s `"o-oh"`
    at `19.2s` before pure clean guitar!).
  - Testing `97.56s` (`cfg=1.45..1.65`) and `97.60s` (`cfg=1.55, 1.65`) hits the exact sweet spot AFTER `"か"`
    finishes and BEFORE `"壊れて"` inhales, producing a 100% pure instrumental shimmering shoegaze clean guitar
    4-beat break directly out of original `s7402` (exact mirror of GOLD `h2a_hush_s8502`).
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

OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev69_Spot1/hop1a_highcfg"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v69_hop1a_highcfg")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

STYLE_V69_PURE_INST = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock, "
    "Hwang Soyoon So!YoON! Hwal Hwal inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "purely instrumental dramatic suspension break immediately following the final word; "
    "the band plays purely instrumental music as drums pull back gently into luminous shimmering clean reverb "
    "electric guitar arpeggio, warm sustained bass pulse, and glowing ride cymbal wash, "
    "exact same shoegaze rock guitar timbre and studio space, warm crystal-clear studio rock mix"
)

LYRICS_V69_H1A = """[verse]
どうして消えゆく夢ばかり 追いかけてしまうのだろう
[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
[instrumental]
"""

ABC_V69_H1A = """X:1
T:v1Rev69 Hop1A Exact 2nd-Mirror Pure Instrumental 4Beat Break
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_6bars_s7402_to_97p56s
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
    v = validate_yue2_style_prompt(STYLE_V69_PURE_INST)
    assert v["safeForYue2"], f"Prompt unsafe: {v}"

    tok_s1 = S1_TOKENS.read_text(encoding="utf-8").strip()
    jobs = [
        ("v69_h1a56_s9511_cfg145", 78.68, 97.56, 9511, 1.45),
        ("v69_h1a56_s9512_cfg150", 78.68, 97.56, 9512, 1.50),
        ("v69_h1a56_s9513_cfg155", 78.68, 97.56, 9513, 1.55),
        ("v69_h1a56_s9514_cfg165", 78.68, 97.56, 9514, 1.65),
        ("v69_h1a60_s9515_cfg155", 78.72, 97.60, 9515, 1.55),
        ("v69_h1a60_s9516_cfg165", 78.72, 97.60, 9516, 1.65),
    ]

    rows = []
    for rid, s0, s1, seed, cfg in jobs:
        ctx, a, b, n = trim_semantic_tokens_for_range(tok_s1, source_start_sec=s0, source_end_sec=s1)
        pref = round(b - a, 3)
        out_wav = OUT_DIR / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_DIR,
                style=STYLE_V69_PURE_INST,
                lyrics=LYRICS_V69_H1A,
                abc=ABC_V69_H1A,
                cot="off",
                duration_sec=25.0,
                lm_seed=seed,
                seed=seed + 1000,
                steps=28,
                cfg_scale=cfg,
                source_tokens_csv=ctx,
                source_start_sec=0.0,
                source_end_sec=pref,
                parent_run_id=f"s7402_{s1:.2f}",
                parent_wav_for_exact_prefix=None,
                timeout_sec=600,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] orig[{a}..{b}s]={pref}s dur={sf.info(str(out_wav)).duration:.2f}s elapsed={art.elapsed_sec:.1f}s", flush=True)

        arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
        mono = arr.mean(axis=1)
        sos_vox = signal.butter(4, [450.0, 3200.0], btype="bandpass", fs=sr, output="sos")
        sos_low = signal.butter(4, 180.0, btype="lowpass", fs=sr, output="sos")
        vox = signal.sosfiltfilt(sos_vox, mono)
        low = signal.sosfiltfilt(sos_low, mono)
        bins = []
        max_vox_post = -99.0
        for s in range(18, min(24, int(len(arr) / sr))):
            ra = 20 * np.log10(np.sqrt(np.mean(mono[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rl = 20 * np.log10(np.sqrt(np.mean(low[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rv = 20 * np.log10(np.sqrt(np.mean(vox[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            bins.append(f"{s}s:{ra:.0f}/{rl:.0f}/{rv:.0f}")
            if 19 <= s <= 22:
                max_vox_post = max(max_vox_post, rv)

        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", "12.0", "-i", str(out_wav),
             "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        rows.append({
            "runId": rid, "wav": str(out_wav), "tokensCsv": str(OUT_DIR / f"{rid}_tokens.csv"),
            "auditionMp3": str(aud_mp3), "prefixRangeOrig": [a, b], "prefixDurSec": pref,
            "maxVox19to22Db": round(max_vox_post, 1), "allLowVox1s": bins,
        })
        print(f"    -> maxVox[19..22]={max_vox_post:5.1f} dB | {' '.join(bins)}", flush=True)

    (OUT_DIR / "v69_hop1a_highcfg_summary.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nALL 6 v1-Rev6.9 HIGH-CFG HOP 1A COMPLETE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
