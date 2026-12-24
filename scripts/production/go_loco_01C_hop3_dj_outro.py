#!/usr/bin/env python3
"""Go_Loco_TechHouse_01 Track C ('Bazaar Reed 129' — Full Ibiza Club Mix) — Stage 4 / Hop 3 (DJ Strip-Down & Bookend Outro).

Anchored BIT-EXACT on Ear-Approved Hop 2 Winner:
  `th01C_h2_1_reed_breakdown_unodostres_climax_ctx160_s15401`
  - Exact locked tempo: `129.20 BPM` (`0.000 BPM` drift across all 3 acts!)
  - Anchor frame: `START_FRAME = 4498` (`179.92s`, exact Beat 88 downbeat right after the soaring
    Middle-Eastern reed phrase completes its peak bar at 2:59.9!).

Hop 3 (`+42s` target, `allow_end = True`, low-inertia `ar_ctx = 90 / 75`, 2 candidates for direct ear selection):
  - Act IV — Sleek DJ Strip-Down & Exotic Solo Reed Bookend Outro (`~3:00 -> ~3:42`):
    1. Cleanly strips back the peak-hour brass & climax layers into a hypnotic, DJ-mixable rolling minimal
       tech-house outro (tight kick, sub-bass, crisp hi-hats & tribal Afro-Latin congas).
    2. Drops the kick out cleanly in the final bars, leaving echoing tribal congas and a haunting solo
       Middle-Eastern/Balkan reed/clarinet farewell motif bookending 0:00-0:07, resolving naturally to silence!
    3. Explicitly suppresses re-drops, snare risers, and continuous singing via score_contrastive CFG.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import validate_yue2_style_prompt
from scripts.production.go_loco_01C_hop1_groove_evolution import (
    DATA_DIR,
    NEGATIVE_LYRICS_CLUB,
    NEGATIVE_STYLE_CLUB,
    OUT_ROOT,
    run_club_hop,
)

H2_CID = "th01C_h2_1_reed_breakdown_unodostres_climax_ctx160_s15401"
H2_DIR = OUT_ROOT / "03_hop2_breakdown_climax" / H2_CID
H3_DIR = OUT_ROOT / "04_hop3_dj_outro"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/go_loco_01C_h3"
)
for d in (H3_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_WAV = H2_DIR / f"{H2_CID}_full.wav"
PARENT_TOK = H2_DIR / f"{H2_CID}_tokens.csv"
PARENT_LAT = H2_DIR / f"{H2_CID}_latents.vae"
PARENT_REQ = json.loads((H2_DIR / f"{H2_CID}_request.json").read_text(encoding="utf-8"))

TOTAL_PARENT_FRAMES = int(PARENT_REQ["total_frames"])
START_FRAME = 4498  # 179.92s — exact Beat 88 downbeat right at 2:59.92!
STOP_FRAME = TOTAL_PARENT_FRAMES

NEG_OUTRO_CLUB = (
    NEGATIVE_STYLE_CLUB
    + ", snare roll buildup, tension riser, big drop, second climax, sudden loud drop, shouting, loud brass fanfare"
)

STYLE_C_H3_1 = (
    "Instrumental Ibiza underground minimal tech house DJ outro, Balkan-Latin groove house, 129 bpm, D# phrygian minor, "
    "gradually stripping down smoothly from the peak climax into a sleek hypnotic minimal club outro groove of tight "
    "four-on-the-floor kick, rolling sub-bass, crisp offbeat hi-hats and Afro-Latin congas, gently fading out the kick "
    "and bass in the final bars to leave echoing tribal congas and a haunting solitary Middle-Eastern solo reed and "
    "clarinet farewell phrase echoing the track opening before resolving cleanly to natural silence, strictly instrumental"
)

LYRICS_C_H3_1 = "[instrumental]\n\n[outro]\n"

STYLE_C_H3_2 = (
    "Instrumental late-night Ibiza minimal tech house closing outro, 129 bpm, D# phrygian minor, "
    "winding down cleanly after the final climax into stripped rolling minimal percussion, deep bouncing sub-bass and "
    "tribal Latin conga taps, peeling away instruments bar by bar until only warm echoing hand percussion and a final "
    "expressive solo Balkan reed note linger and decay gently to a calm complete ending, crisp club mix, strictly instrumental"
)

LYRICS_C_H3_2 = "[instrumental]\n\n[outro]\n"


def main() -> None:
    for nm, s in [("C_H3_1", STYLE_C_H3_1), ("C_H3_2", STYLE_C_H3_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, lyrics, ar_ctx, cfg, seed in [
        ("th01C_h3_1_dj_stripdown_reed_outro_ctx90_s15501", STYLE_C_H3_1, LYRICS_C_H3_1, 90, 2.25, 15501),
        ("th01C_h3_2_minimal_conga_fade_outro_ctx75_s15502", STYLE_C_H3_2, LYRICS_C_H3_2, 75, 2.30, 15502),
    ]:
        r = run_club_hop(
            cid, style, lyrics, ar_ctx, cfg, seed,
            parent_wav=PARENT_WAV,
            parent_tok=PARENT_TOK,
            parent_lat=PARENT_LAT,
            orig_style=PARENT_REQ["style"],
            orig_lyrics=PARENT_REQ["lyrics"],
            noise_runs=PARENT_REQ["noise_runs"],
            start_frame=START_FRAME,
            stop_frame=STOP_FRAME,
            target_length=1050,  # +42.0s -> ~3:42!
            earliest=800,
            longest=1250,
            allow_end=True,
            out_dir=H3_DIR,
            aud_dir=AUD_DIR,
            negative_style=NEG_OUTRO_CLUB,
            negative_lyrics=NEGATIVE_LYRICS_CLUB,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | BPM={r['bpm']} | "
            f"seam={r['seamDeltaRatio']} | prot={r['protectionPassed']} | AI={r['audioIntegrity']} | "
            f"vocAct={r['vocalActivePct']}% | stop={r['stopReason']} | stems={r['newDemucsStemsDb']} | arc={r['rmsArcDb']}",
            flush=True,
        )

    out_json = DATA_DIR / "trackC_hop3_outro_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
