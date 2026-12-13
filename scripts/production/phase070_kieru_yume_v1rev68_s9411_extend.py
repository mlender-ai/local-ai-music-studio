#!/usr/bin/env python3
"""〈消えゆく夢を抱いて〉 v1-Rev6.8 Stage 2B — Extend Winning Zero-Splice `s9411` (`dur=48s`) + 2 Tight 4-Beat Drumless Seeds.

`v68_h1bB_s9411_cfg124` nailed BOTH:
  - 100% ZERO-SPLICE `裂け目から漏れ出す 微かな息遣い` -> `この夜はなぜ こんなにも深く沈むのか` (ZERO 1:40 cut-off!)
  - TRUE drumless/bassless ethereal shimmering clean guitar break (`low = -31..-40 dB`!) -> fragile intimate
    `"こわれてしまっても..."`, cutting off ONLY because `duration_sec=35.4` ran out mid-line!

Re-running deterministic `seed=9411, cfg=1.24` with `duration_sec=48.0` completes `"こわれてしまってもいいよ、このままで"`
all the way into the Chorus 1 launch, and 2 sibling `cfg=1.24` seeds (`9421`, `9422`) from `s9303[16.00..35.00s]`
target a tight 4-beat break directly into drumless whisper!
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

H1A_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev68_Spot1/hop1a_from_v1"
S9303_TOK = H1A_DIR / "v68_h1a_s9303_cfg132_tokens.csv"
OUT_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v1Rev68_Spot1/hop1b_extended"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/v68_hop1b_ext")
OUT_DIR.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

STYLE_V68_H1B = (
    "cinematic Japanese shoegaze, psychedelic dream-pop, slow emotional indie alternative rock ballad, "
    "Hwang Soyoon So!YoON! Hwal Hwal and Utada Hikaru inspired, 76 bpm, Bb major (Ebmaj7-Dm7-Cm7-F7-Bbmaj7), "
    "continuing seamlessly right out of the 4-beat shimmering clean guitar instrumental break; "
    "drums and bass drop away completely leaving ONLY hushed floating clean reverb electric guitar chords in airy quiet space, "
    "as the exact same fragile intimate breathy Japanese female vocal whispers softly, vulnerably, and achingly "
    "in stripped-back sparse silence, followed by a breathless half-second quiet pause before exploding with crashing "
    "rock drums and heavy fuzz-distorted guitars into the massive soaring chorus, warm crystal-clear studio rock mix"
)

LYRICS_V68_H1B = """[pre-chorus]
裂け目から漏れ出す 微かな息遣い
この夜はなぜ こんなにも深く沈むのか
[instrumental]
[pre-chorus]
こわれてしまってもいいよ、このままで
[chorus]
ああ、すべてが煙のように散るだけなのか
いちばん熱く砕けながら 燃え上がるよ
"""

ABC_V68_H1B = """X:1
T:v1Rev68 Zero-Splice Drumless Whisper Into Chorus 1
M:4/4
L:1/16
Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:Bb
% prefix_PreChorus1_Lines1to2_plus_4beat_instrumental_break
V: Vocal
"Bbmaj7"B8z8|
"Ebmaj7"z4B2c2d4c2B2|"Dm7"c4B2A2F4z4|
"Cm7"z2G2A2B2c4B2A2|"F7"c4B2A2G4z4|
"Ebmaj7"z16|
V: Ins
Z5|E2B2g2f2e4d4|
% NEW_DRUMLESS_INTIMATE_WHISPER_over_ONLY_floating_clean_guitar_then_explosive_Chorus1
V: Vocal
"Dm7"z2A2B2c2d4c2B2|"Cm7"c4B2A2"F7"G6z2|
"Ebmaj7"d8c4B4|"Dm7"c4B2A2B4z4|"Cm7"z2G2A2B2c4d4|"Bbmaj7"d8z8|
V: Ins
Z2|
E2B2e2g2b4e4|D2A2d2f2a4d4|C2G2c2e2g4c4|B,2F2B2d2f4B4|
"""


def main() -> None:
    t0 = time.time()
    v = validate_yue2_style_prompt(STYLE_V68_H1B)
    assert v["safeForYue2"]
    raw_tok = S9303_TOK.read_text(encoding="utf-8").strip()

    jobs = [
        ("v68_h1bB_s9411_ext48", 16.00, 35.92, 9411, 1.24, 48.0),
        ("v68_h1bB_s9421_cfg124", 16.00, 35.00, 9421, 1.24, 45.0),
        ("v68_h1bB_s9422_cfg122", 16.00, 35.00, 9422, 1.22, 45.0),
    ]
    rows = []
    for rid, s0, s1, seed, cfg, dur in jobs:
        ctx, a, b, n = trim_semantic_tokens_for_range(raw_tok, source_start_sec=s0, source_end_sec=s1)
        pref = round(b - a, 3)
        out_wav = OUT_DIR / f"{rid}.wav"
        if not out_wav.is_file():
            art = run_yue2_native_generation(
                run_id=rid,
                out_dir=OUT_DIR,
                style=STYLE_V68_H1B,
                lyrics=LYRICS_V68_H1B,
                abc=ABC_V68_H1B,
                cot="off",
                duration_sec=dur,
                lm_seed=seed,
                seed=seed + 1000,
                steps=28,
                cfg_scale=cfg,
                source_tokens_csv=ctx,
                source_start_sec=0.0,
                source_end_sec=pref,
                parent_run_id="s9303_ext",
                parent_wav_for_exact_prefix=None,
                timeout_sec=600,
            )
            out_wav = Path(art.wav_path)
            print(f"  [{rid}] pref={pref}s dur={sf.info(str(out_wav)).duration:.2f}s stop={art.stop_reason} elapsed={art.elapsed_sec:.1f}s", flush=True)

        arr, sr = sf.read(str(out_wav), dtype="float64", always_2d=True)
        mono = arr.mean(axis=1)
        sos_low = signal.butter(4, 180.0, btype="lowpass", fs=sr, output="sos")
        low = signal.sosfiltfilt(sos_low, mono)
        bins = []
        for s in range(18, min(int(len(arr) / sr), 46)):
            ra = 20 * np.log10(np.sqrt(np.mean(mono[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            rl = 20 * np.log10(np.sqrt(np.mean(low[s * sr : (s + 1) * sr] ** 2)) + 1e-12)
            bins.append(f"{s}s:{ra:.0f}/{rl:.0f}")
        print(f"    -> {' '.join(bins[:14])}", flush=True)
        print(f"    -> {' '.join(bins[14:])}", flush=True)

        aud_mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-ss", "12.0", "-i", str(out_wav),
             "-ar", "44100", "-ac", "2", "-b:a", "192k", str(aud_mp3)],
            check=True,
        )
        rows.append({"runId": rid, "wav": str(out_wav), "auditionMp3": str(aud_mp3), "pref": pref})

    (OUT_DIR / "v68_ext_summary.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nALL 3 EXTENDED CANDIDATES COMPLETE in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
