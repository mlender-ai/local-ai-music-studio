#!/usr/bin/env python3
"""HardTechno_01 Track A ('Night Patrol Danger 137') — Stage 3 / Hop 2 (Act III Peak-Hour Climax).

Anchored BIT-EXACT on Ear-Selected Hop 1 (`np_h1_1_locked_street_stomp_ctx380_s17201`, 0:00-2:00.24):
  - Exact Bar 9 Beat 1 kick re-entry right after the 1:55-1:58.5 iconic R2 riff solo turn:
    `START_FRAME = 2973` (`118.92s`, exact `137.20 BPM` `0.00` drift!).
  - Generates `~62.4s` -> total `~3:01.3` (`181.3s`) of relentless Berlin warehouse peak-hour climax
    strictly locked to `R2`'s `137.20 BPM`, `E minor` heavy kick, sub-bass, and dark industrial acid riff.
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

H1_WIN_DIR = OUT_ROOT / "02_hop1_locked_groove/np_h1_1_locked_street_stomp_ctx380_s17201"
PARENT_WAV = H1_WIN_DIR / "np_h1_1_locked_street_stomp_ctx380_s17201_full.wav"
PARENT_TOK = H1_WIN_DIR / "np_h1_1_locked_street_stomp_ctx380_s17201_tokens.csv"
PARENT_LAT = H1_WIN_DIR / "np_h1_1_locked_street_stomp_ctx380_s17201_latents.vae"
PARENT_REQ = json.loads((H1_WIN_DIR / "np_h1_1_locked_street_stomp_ctx380_s17201_request.json").read_text(encoding="utf-8"))

H2_DIR = OUT_ROOT / "03_hop2_peak_climax"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/hard_techno_01A_h2"
)
for d in (H2_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

TOTAL_PARENT_FRAMES = int(PARENT_REQ["total_frames"])
START_FRAME = 2973  # 118.92s — exact Bar 9 Beat 1 kick slam after R2 riff callback!
STOP_FRAME = TOTAL_PARENT_FRAMES

STYLE_NP_H2_1 = (
    "Peak-hour relentless dark Berlin warehouse industrial hard techno climax, 137 bpm, E minor, "
    "exploding straight out of the heavy distorted four-on-the-floor 909 kick and colossal sub-bass rumble, "
    "driving the exact filthy locked dark electro-techno acid riff at maximum club intensity with crisp 16th-note "
    "open 909 hi-hats, slamming warehouse claps, metallic industrial percussion rolls, dark resonant filter climbs "
    "and one brief tight two-bar kick-drop tension fill before launching straight back into the heaviest peak-time "
    "sub-bass stomp, stripped cold dark midrange, zero singing, strictly instrumental underground techno weapon"
)
LYRICS_NP_H2_1 = "[instrumental]\n\n[instrumental]\n\n[instrumental]\n\n[instrumental]\n"

STYLE_NP_H2_2 = (
    "Dark French industrial electro hard techno peak-time climax, 137 bpm, E minor, "
    "pounding relentlessly with a massive distorted 909 kick drum, chest-rattling sub-bass and the exact gritty "
    "locked robotic acid-techno bassline riff, building fierce warehouse tension through crisp metallic hi-hats "
    "and slamming claps into one short razor-tight four-bar tension pause punctuated by one ice-cold dry single-word "
    "spoken trigger before slamming straight back into the heaviest final peak climax groove, "
    "cold stripped minimal midrange, crushing Berlin club low-end"
)
LYRICS_NP_H2_2 = """[instrumental]

[instrumental]

[bridge]
Danger

[instrumental]

[instrumental]
"""


def main() -> None:
    specs = [
        ("np_h2_1_peak_warehouse_climax_ctx360_s17301", STYLE_NP_H2_1, LYRICS_NP_H2_1, 360, 1.85, 17301),
        ("np_h2_2_danger_turn_climax_ctx300_s17302", STYLE_NP_H2_2, LYRICS_NP_H2_2, 300, 1.85, 17302),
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
            target_length=1560,  # ~62.4s -> total ~3:01.3
            earliest=1450,
            longest=1640,
            allow_end=False,
            out_dir=H2_DIR,
            aud_dir=AUD_DIR,
        )
        results.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s | BPM={r['bpm']} | subVsMid={r['subVsMidDb']:+.2f}dB | "
            f"bass-other={r['bassMinusOtherDb']:+.2f}dB | sim4={r['motif4BarSim']} | vocAct={r['vocalActivePct']}% | "
            f"seam={r['seamDeltaRatio']} | prot={r['protectionPassed']} | AI={r['audioIntegrity']} | subArc={r['subBass35_110HzArcDb']}",
            flush=True,
        )

    out_json = DATA_DIR / "track01A_nightpatrol_hop2_candidates.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
