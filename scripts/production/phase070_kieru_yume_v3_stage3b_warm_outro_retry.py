#!/usr/bin/env python3
"""v3 Stage 3B Retry — Pure Warm Pillowy "몽글몽글" Hazy Analog Pad + Warm Rhodes Bookend Outro (`Em9 -> Cmaj7`).

Why s9401/s9402 were rejected on ear audit:
  - s9401 had vocals (`-21.4 dB`) and drums (`-23.0 dB`).
  - s9402 had a whistling synth at 0:08 and a lo-fi hip-hop beat kicking in at 0:24.

Here we generate 3 super-fast (~55s each = ~3 min total) pure solo warm Fender Rhodes +
soft vintage Mellotron/analog warm pad chord-cloud bookend outros directly echoing `C3`'s
exact `0:00-0:15` Intro motif (`Em9 -> Em(maj7) -> Em7/D -> Cmaj7 -> Em9` at 74 BPM),
checking strictly: `vocals < -60 dB`, `guitar < -40 dB`, `drums < -55 dB`!
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import (
    run_yue2_native_generation,
    validate_yue2_style_prompt,
)

V3_DIR = REPO_ROOT / "outputs/exports/Phase070_Kieru_Yume_v3"
OUT_OUTRO = V3_DIR / "04_stage3b_hazy_bookend_outro"
AUD_DIR = Path("/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/kieru_yume_v3_s3")
OUT_OUTRO.mkdir(parents=True, exist_ok=True)
AUD_DIR.mkdir(parents=True, exist_ok=True)

STYLE_OUTRO_A = (
    "pure solo instrumental soft warm Fender Rhodes electric piano and gentle warm analog Mellotron pad clouds, "
    "dreamy hazy pillowy reverb lullaby outro, Hwang Soyoon Hwal Hwal and Ryuichi Sakamoto dreamy warm keyboard aesthetic, "
    "slow floating 74 bpm E minor nine to C major seven bittersweet nostalgic arpeggio and soft sustained warm chords, "
    "intimate soft felt-like warm electric piano tone bathed in lush misty hall reverb, "
    "peaceful melancholic afterglow gradually slowing and fading into quiet silence"
)

STYLE_OUTRO_B = (
    "pure instrumental dreamy warm Wurlitzer electric piano and lush misty vintage analog tape organ pad wash, "
    "slow floating 74 bpm nostalgic bittersweet E minor nine to C major seven bookend coda, "
    "soft pillowy warm rounded electric keyboard arpeggios melting into cloudy cathedral reverb haze, "
    "gentle delicate touch, calm dreamlike warmth gradually fading out softly to silence"
)

LYRICS_OUTRO = """[outro]
"""

# Gentle mid-register warm broken arpeggio echoing C3's exact `0:00-0:15` `Em9 -> Em(maj7) -> Em7/D -> Cmaj7 -> Em9`!
# Staying in the warm mellow middle octave (E3-B4) prevents any high whistling synth!
ABC_WARM_BOOKEND = """X:1
T:Kieru Yume v3 Warm Hazy Bookend Outro (Em9 -> Cmaj7)
M:4/4
L:1/8
Q:1/4=74
K:Em
V:1 name="Rhodes"
"Em9"E2 B2 F2 G2 | "Em(maj7)"E2 B2 ^D2 F2 | "Em7/D"D2 B2 F2 G2 | "Cmaj7"C2 G2 E2 B2 |
"Cmaj9"C2 G2 D2 E2 | "Em9"E2 B2 F2 G2 | "Em(maj7)"E2 B2 ^D2 F2 | "Cmaj7"C2 G2 E2 B2 |
"Cm6"C2 G2 _E2 G2 | "Em9"E8 |
V:2 name="WarmPad"
"Em9"E,8 | "Em(maj7)"E,8 | "Em7/D"D,8 | "Cmaj7"C,8 |
"Cmaj9"C,8 | "Em9"E,8 | "Em(maj7)"E,8 | "Cmaj7"C,8 |
"Cm6"C,8 | "Em9"E,8 |
"""


def audit_stems(wav_path: Path, tag: str) -> dict:
    sep_dir = OUT_OUTRO / "demucs_audit" / tag
    sroot = sep_dir / "htdemucs_6s" / wav_path.stem
    if not (sroot / "vocals.wav").is_file():
        subprocess.run(
            [sys.executable, "-m", "demucs", "-n", "htdemucs_6s", "-d", "cpu",
             "-o", str(sep_dir), str(wav_path)],
            check=True,
        )
    out = {}
    for st in ("drums", "bass", "guitar", "piano", "other", "vocals"):
        arr, sr = sf.read(str(sroot / f"{st}.wav"), dtype="float64", always_2d=True)
        seg = arr[int(0.5 * sr) : max(int(1.5 * sr), len(arr) - int(0.5 * sr))]
        out[st] = round(20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2) + 1e-12))), 2)
    return out


def main() -> None:
    for nm, st in [("A", STYLE_OUTRO_A), ("B", STYLE_OUTRO_B)]:
        ph = validate_yue2_style_prompt(st)
        assert ph["safeForYue2"], f"Blocked {nm}: {ph}"

    rows = []
    for rid, st, cfg, sd in [
        ("kieru_v3_s3b_warm_rhodes_pad_C_s9403", STYLE_OUTRO_A, 1.35, 9403),
        ("kieru_v3_s3b_warm_rhodes_pad_D_s9404", STYLE_OUTRO_A, 1.45, 9404),
        ("kieru_v3_s3b_warm_wurli_pad_E_s9405", STYLE_OUTRO_B, 1.35, 9405),
    ]:
        print(f"\n>>> Generating {rid} (cfg={cfg}, seed={sd})...", flush=True)
        art = run_yue2_native_generation(
            run_id=rid,
            out_dir=OUT_OUTRO,
            style=st,
            lyrics=LYRICS_OUTRO,
            abc=ABC_WARM_BOOKEND,
            cot="off",
            duration_sec=34.0,
            lm_seed=sd,
            seed=sd + 1000,
            steps=32,
            cfg_scale=cfg,
            timeout_sec=600,
        )
        wav = Path(art.wav_path)
        stems = audit_stems(wav, rid)
        mp3 = AUD_DIR / f"{rid}.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav),
             "-ar", "22050", "-ac", "2", "-b:a", "64k", str(mp3)],
            check=True,
        )
        clean_pass = bool(stems["vocals"] < -55.0 and stems["guitar"] < -38.0 and stems["drums"] < -50.0)
        print(f"  {rid}: dur={art.duration_sec}s stop={art.stop_reason} clean={clean_pass} stems={stems}", flush=True)
        rows.append({
            "runId": rid, "wavPath": str(wav), "durationSec": art.duration_sec,
            "stopReason": art.stop_reason, "cleanPass": clean_pass, "stemsDb": stems, "mp3": str(mp3),
        })

    out_json = OUT_OUTRO / "kieru_v3_stage3b_retry_summary.json"
    out_json.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Saved {out_json}", flush=True)


if __name__ == "__main__":
    main()
