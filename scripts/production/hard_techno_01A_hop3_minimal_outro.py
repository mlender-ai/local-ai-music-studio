#!/usr/bin/env python3
"""HardTechno_01 Track A ('Night Patrol Danger 137') — Stage 4 / Hop 3 (Act IV Climax Finish & Minimal DJ Outro).

Anchored BIT-EXACT on Ear-Selected Hop 2 (`np_h2_2_danger_turn_climax_ctx300_s17302`, 0:00-3:01.32):
  - Exact Bar 2 Beat 1 of the final climax drop: `START_FRAME = 4501` (`180.04s`, `137.20 BPM` locked).
  - Uses low AR context (`ar_ctx = 95 / 75`) + `allow_end = True` to drive the final peak climax for ~16-20s
    and then cleanly strip down into a minimal Berlin DJ outro & dark night-warehouse tail (`~3:36-3:42`)
    so the beat-locked police cruiser siren can echo out into stillness (mirroring Brodinski's outro).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import validate_yue2_style_prompt
from scripts.production.hard_techno_01A_hop1_locked_groove import (
    DATA_DIR,
    OUT_ROOT,
    run_techno_hop,
)

H2_WIN_DIR = OUT_ROOT / "03_hop2_peak_climax/np_h2_2_danger_turn_climax_ctx300_s17302"
PARENT_WAV = H2_WIN_DIR / "np_h2_2_danger_turn_climax_ctx300_s17302_full.wav"
PARENT_TOK = H2_WIN_DIR / "np_h2_2_danger_turn_climax_ctx300_s17302_tokens.csv"
PARENT_LAT = H2_WIN_DIR / "np_h2_2_danger_turn_climax_ctx300_s17302_latents.vae"
PARENT_REQ = json.loads((H2_WIN_DIR / "np_h2_2_danger_turn_climax_ctx300_s17302_request.json").read_text(encoding="utf-8"))

H3_DIR = OUT_ROOT / "04_hop3_minimal_outro"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/hard_techno_01A_h3"
)
for d in (H3_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

TOTAL_PARENT_FRAMES = int(PARENT_REQ["total_frames"])
START_FRAME = 4501  # 180.04s — exact Bar 2 Beat 1 of final climax drop!
STOP_FRAME = TOTAL_PARENT_FRAMES

NEGATIVE_STYLE_OUTRO = (
    "new climax, new chorus, loud snare buildup, pop singing, melodic vocals, female soprano, "
    "brass, saxophone, violin, guitar solo, bright trance melody, loud continuous ending without fade"
)
NEGATIVE_LYRICS_OUTRO = (
    "[chorus]\nLoud continuous singing vocals and massive brand new drop\n"
)

STYLE_NP_H3_1 = (
    "Dark Berlin warehouse industrial hard techno minimal DJ outro, 137 bpm, E minor, "
    "driving the final heavy distorted 909 kick and filthy rolling sub-bass groove for eight final bars "
    "before stripping away elements smoothly bar by bar into sparse pounding kick, crisp offbeat hi-hats, "
    "filtering dark bass echoes and finally dropping the kick into a haunting dark cavernous warehouse sub-drone "
    "fading cleanly into stillness, strictly instrumental club ending"
)
LYRICS_NP_H3_1 = "[outro]\n[instrumental]\n\n[outro]\n"

STYLE_NP_H3_2 = (
    "Cold French industrial electro hard techno strip-down outro, 137 bpm, E minor, "
    "riding the heavy four-on-the-floor kick and dark gritty E minor bassline out of the climax, "
    "gradually filtering down the synth riff and percussion into minimal dark warehouse kick pulses "
    "and deep echoing ambient street stillness ending cleanly on a dark resolving sub tail, strictly instrumental"
)
LYRICS_NP_H3_2 = "[outro]\n[instrumental]\n"


def main() -> None:
    specs = [
        ("np_h3_1_dj_stripdown_warehouse_outro_ctx95_s17401", STYLE_NP_H3_1, LYRICS_NP_H3_1, 95, 1.90, 17401),
        ("np_h3_2_filtered_night_outro_ctx75_s17402", STYLE_NP_H3_2, LYRICS_NP_H3_2, 75, 1.90, 17402),
    ]
    for cid, style, *_ in specs:
        ph = validate_yue2_style_prompt(style)
        assert ph["safeForYue2"], ph

    results = []
    for cid, style, lyrics, ar_ctx, cfg, seed in specs:
        r = run_techno_hop(
            cid,
            style,
            lyrics,
            ar_ctx,
            cfg,
            seed,
            parent_wav=PARENT_WAV,
            parent_tok=PARENT_TOK,
            parent_lat=PARENT_LAT,
            orig_style=PARENT_REQ["style"],
            orig_lyrics=PARENT_REQ["lyrics"],
            noise_runs=PARENT_REQ["noise_runs"],
            start_frame=START_FRAME,
            stop_frame=STOP_FRAME,
            target_length=960,  # ~38.4s -> total ~3:38.4
            earliest=750,
            longest=1150,
            allow_end=True,
            out_dir=H3_DIR,
            aud_dir=AUD_DIR,
            negative_style=NEGATIVE_STYLE_OUTRO,
            negative_lyrics=NEGATIVE_LYRICS_OUTRO,
        )
        results.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s | BPM={r['bpm']} | subVsMid={r['subVsMidDb']:+.2f}dB | "
            f"vocAct={r['vocalActivePct']}% | seam={r['seamDeltaRatio']} | prot={r['protectionPassed']} | "
            f"AI={r['audioIntegrity']} | reason={r['stopReason']} | subArc={r['subBass35_110HzArcDb']}",
            flush=True,
        )

    out_json = DATA_DIR / "track01A_nightpatrol_hop3_outro_candidates.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
