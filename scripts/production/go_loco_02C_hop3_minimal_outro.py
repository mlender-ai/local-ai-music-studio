#!/usr/bin/env python3
"""Go_Loco_TechHouse_02 Track C ('Sub Pit Loco' — Heavy-Bass Hypnotic Club Mix) — Stage 4 / Hop 3 (Minimal DJ Outro).

Anchored BIT-EXACT on Ear-Approved Hop 2 Winner:
  `spl_h2_1_single_breakdown_heavy_return_ctx180_s16201`
  - Exact locked tempo: `123.05 BPM` (`0.000 BPM` drift across all 3 acts!)
  - Anchor frame: `START_FRAME = 4502` (`180.08s`, exact Beat 72 downbeat at 3:00.08!).

Hop 3 (`+34s` target -> total `~3:34`, `allow_end = True`, low-inertia `ar_ctx = 90 / 65`):
  - Cleanly peels back the peak-hour climax layers into a tight minimal DJ outro of dry kick and pulsing
    low-pass filtered dark sub-bass, then releases the kick into cavernous dark sub-resonance decaying
    organically into complete stillness — ZERO re-drop, ZERO bright melodies, ZERO vocals!
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import validate_yue2_style_prompt
from scripts.production.go_loco_02C_hop1_locked_groove import (
    DATA_DIR,
    NEGATIVE_LYRICS_HEAVY_LOCK,
    NEGATIVE_STYLE_HEAVY_LOCK,
    OUT_ROOT,
    run_heavy_hop,
)

H2_CID = "spl_h2_1_single_breakdown_heavy_return_ctx180_s16201"
H2_DIR = OUT_ROOT / "03_hop2_breakdown_return" / H2_CID
H3_DIR = OUT_ROOT / "04_hop3_minimal_outro"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/go_loco_02C_h3"
)
for d in (H3_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_WAV = H2_DIR / f"{H2_CID}_full.wav"
PARENT_TOK = H2_DIR / f"{H2_CID}_tokens.csv"
PARENT_LAT = H2_DIR / f"{H2_CID}_latents.vae"
PARENT_REQ = json.loads((H2_DIR / f"{H2_CID}_request.json").read_text(encoding="utf-8"))

TOTAL_PARENT_FRAMES = int(PARENT_REQ["total_frames"])
START_FRAME = 4502  # 180.08s — exact Beat 72 downbeat (180.081s)!
STOP_FRAME = TOTAL_PARENT_FRAMES

NEG_OUTRO_HEAVY = (
    NEGATIVE_STYLE_HEAVY_LOCK.replace(", long ambient breakdown, quiet interlude", "")
    + ", snare roll buildup, tension riser, big drop, second climax, sudden loud drop, shouting, loud distortion riser"
)

STYLE_SPL_H3_1 = (
    "Pure instrumental dark minimal warehouse tech house closing DJ outro, 123 bpm, G# minor phrygian, "
    "gradually peeling away the peak-hour layers into a hypnotic stripped minimal groove of tight dry kick and "
    "low-pass filtered dark rolling sub-bass, then dropping the kick out cleanly in the final bars to leave deep "
    "echoing cavernous sub resonance gently fading away into complete calm silence, strictly instrumental"
)

STYLE_SPL_H3_2 = (
    "Pure instrumental late-night afterhours minimal tech house wind-down outro, 123 bpm, G# minor phrygian, "
    "smoothly filtering down the heavy rolling bassline and dry kick bar by bar into sparse stripped sub pulses "
    "and cavernous dark warehouse decay resolving cleanly to complete stillness and silence, strictly instrumental"
)

LYRICS_OUTRO = "[outro]\n"


def main() -> None:
    for nm, s in [("SPL_H3_1", STYLE_SPL_H3_1), ("SPL_H3_2", STYLE_SPL_H3_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("spl_h3_1_dj_stripdown_sub_outro_ctx90_s16301", STYLE_SPL_H3_1, 90, 2.30, 16301),
        ("spl_h3_2_filtered_winddown_outro_ctx65_s16302", STYLE_SPL_H3_2, 65, 2.35, 16302),
    ]:
        r = run_heavy_hop(
            cid, style, LYRICS_OUTRO, ar_ctx, cfg, seed,
            parent_wav=PARENT_WAV,
            parent_tok=PARENT_TOK,
            parent_lat=PARENT_LAT,
            orig_style=PARENT_REQ["style"],
            orig_lyrics=PARENT_REQ["lyrics"],
            noise_runs=PARENT_REQ["noise_runs"],
            start_frame=START_FRAME,
            stop_frame=STOP_FRAME,
            target_length=850,  # +34.0s -> ~3:34!
            earliest=600,
            longest=1050,
            allow_end=True,
            out_dir=H3_DIR,
            aud_dir=AUD_DIR,
            negative_style=NEG_OUTRO_HEAVY,
            negative_lyrics=NEGATIVE_LYRICS_HEAVY_LOCK,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | subVsMid={r['subVsMidDb']:+.2f}dB | "
            f"seam={r['seamDeltaRatio']} | prot={r['protectionPassed']} | AI={r['audioIntegrity']} | "
            f"vocAct={r['vocalActivePct']}% | stop={r['stopReason']} | subArc={r['subBass35_110HzArcDb']}",
            flush=True,
        )

    out_json = DATA_DIR / "track02C_subpitloco_hop3_outro_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
