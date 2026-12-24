#!/usr/bin/env python3
"""Go_Loco_TechHouse_01 Track C ('Bazaar Reed 129' — Full Ibiza Club Mix) — Stage 3 / Hop 2.

Anchored BIT-EXACT on Ear-Approved Hop 1 Winner:
  `th01C_h1_1_tribal_reed_evolution_ctx240_s15301`
  - Exact locked tempo: `129.20 BPM` (`0.00 BPM` drift from V3!)
  - Anchor frame: `START_FRAME = 2858` (`114.32s`) — right at the natural release tail of H1_1's blazing
    1:24-1:54 Balkan saxophone drop (eliminating H1_1's 115-119s dead silence and flowing directly into
    an alive, tense Ibiza club breakdown!).

Hop 2 (`+68.0s` -> cumulative `~3:02.3`, 2 candidates for direct ear selection):
  - Act III — Exotic Reed & Tribal Conga Breakdown -> Snare Roll + Rare Single Cue -> PEAK-HOUR FINAL DROP #2:
    1. Immediately strips the kick out into a tense, electric Ibiza breakdown: deep dark sub-drone, rolling
       tribal Latin congas & woodblocks, and an expressive Middle-Eastern/Balkan solo reed/clarinet motif
       calling back 0:00-0:07.
    2. Builds tension via crisp accelerating snare rolls and percussion hits into ONLY ONE isolated dry
       Spanish DJ cue ("Uno, dos, tres" or "Señorita").
    3. Detonates into the massive peak-hour final club drop at locked 129.2 BPM combining pounding four-on-the-floor
       kick, fat rubbery rolling sub-bass, fiery Balkan saxophone & staccato Latin brass riffs, and dense
       Afro-Latin percussion!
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

H1_CID = "th01C_h1_1_tribal_reed_evolution_ctx240_s15301"
H1_DIR = OUT_ROOT / "02_hop1_groove_evolution" / H1_CID
H2_DIR = OUT_ROOT / "03_hop2_breakdown_climax"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/go_loco_01C_h2"
)
for d in (H2_DIR, AUD_DIR, DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

PARENT_WAV = H1_DIR / f"{H1_CID}_full.wav"
PARENT_TOK = H1_DIR / f"{H1_CID}_tokens.csv"
PARENT_LAT = H1_DIR / f"{H1_CID}_latents.vae"
PARENT_REQ = json.loads((H1_DIR / f"{H1_CID}_request.json").read_text(encoding="utf-8"))

TOTAL_PARENT_FRAMES = int(PARENT_REQ["total_frames"])
START_FRAME = 2858  # 114.32s — right on sax tail release, eliminating 115-119s dead silence!
STOP_FRAME = TOTAL_PARENT_FRAMES

STYLE_C_H2_1 = (
    "Instrumental Ibiza peak-hour minimal tech house DJ track, Balkan-Latin groove house, 129 bpm, D# phrygian minor, "
    "opening directly into an electric kick-out tribal club breakdown with deep dark sub-bass atmosphere, rolling Afro-Latin "
    "congas and shakers, and a haunting exotic Middle-Eastern solo clarinet and reed melody echoing the track theme, "
    "escalating through a crisp accelerating snare drum roll and percussion tension build punctuated by just one brief "
    "isolated dry Spanish DJ cue before exploding into the ultimate peak-hour 129 bpm club climax drop with slamming "
    "four-on-the-floor kick, thick rubbery rolling sub-bassline, blazing virtuosic Balkan saxophone and staccato Latin brass "
    "riff interplay, and energetic tribal conga percussion, predominantly instrumental club weapon, loud crisp mastering"
)

LYRICS_C_H2_1 = """[instrumental]

[bridge]
Uno, dos, tres

[instrumental]

[instrumental]

[instrumental]
"""

STYLE_C_H2_2 = (
    "Instrumental underground Elrow and Ibiza Latin-Balkan tech house climax movement, 129 bpm, D# phrygian minor, "
    "dropping smoothly into a hypnotic stripped tribal breakdown featuring rolling Latin congas, woodblock percussion, "
    "dark tension riser and sultry exotic Balkan saxophone and reed licks, ramping up with tight snare rolls and one "
    "rare isolated dry DJ cue straight into a devastating peak-hour 129 bpm minimal tech-house drop driven by massive "
    "dry club kick, deep bouncy rolling sub-bass, fiery Balkan horn and Latin trumpet stabs, and crisp offbeat hi-hats, "
    "overwhelmingly instrumental dancefloor anthem, punchy modern club DJ mix"
)

LYRICS_C_H2_2 = """[instrumental]

[bridge]
Señorita

[instrumental]

[instrumental]

[instrumental]
"""


def main() -> None:
    for nm, s in [("C_H2_1", STYLE_C_H2_1), ("C_H2_2", STYLE_C_H2_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, lyrics, ar_ctx, cfg, seed in [
        ("th01C_h2_1_reed_breakdown_unodostres_climax_ctx160_s15401", STYLE_C_H2_1, LYRICS_C_H2_1, 160, 2.20, 15401),
        ("th01C_h2_2_tribal_breakdown_senorita_climax_ctx120_s15402", STYLE_C_H2_2, LYRICS_C_H2_2, 120, 2.25, 15402),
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
            target_length=1700,  # +68.0s -> ~3:02.32!
            earliest=1580,
            longest=1800,
            allow_end=False,
            out_dir=H2_DIR,
            aud_dir=AUD_DIR,
            negative_style=NEGATIVE_STYLE_CLUB,
            negative_lyrics=NEGATIVE_LYRICS_CLUB,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | BPM={r['bpm']} | "
            f"seam={r['seamDeltaRatio']} | prot={r['protectionPassed']} | AI={r['audioIntegrity']} | "
            f"vocAct={r['vocalActivePct']}% | stems={r['newDemucsStemsDb']} | arc={r['rmsArcDb']}",
            flush=True,
        )

    out_json = DATA_DIR / "trackC_hop2_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
