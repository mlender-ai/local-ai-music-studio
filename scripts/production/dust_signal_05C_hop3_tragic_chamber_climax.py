#!/usr/bin/env python3
"""DUST SIGNAL OST 05C ('Cinder Elegy' — Dark Chamber-Gothic Cello & Acoustic Frontier Elegy, ~6-Min Suite) — Stage 4 / Hop 3.

Anchored BIT-EXACT on DIRECT-EAR-AUDITED Hop 2B Winner:
  `ost05C_h2b_2_twilight_chamber_duet_ctx320_cfg220_s13212` (`219.919s`, `76.00 BPM` 0.000 drift, `drums=-70.76 dB`,
  `AI=PASS`, zero human vocals — weeping high cello elegy -> sparkling crystalline solo E minor acoustic guitar
  nocturne -> sweeping deep bowed cello & contrabass string swells rising at `201..219s`!).

Anchors at `START_FRAME = 5471` (`218.84s` — exact beat 25.00 bars from `139.92s`, right at peak acoustic + deep
bowed string swell `-8.2..-9.9 dB`!) with `ar_context_limit = 340 / 300` (`205..218.8s`) to generate `+88.0s` (`~5:06.8`):
  - Act IV — Cinder Elegy (Monumental Tragic Symphonic Chamber-Acoustic Climax):
    1. Blossoms organically out of Act III's surging deep string swell into the suite's heartbreaking tragic peak:
       soaring weeping solo bowed cello, lush layered dark chamber strings (cellos, violas, somber expressive
       violins in sweeping minor counterpoint), deep cavernous contrabass pedal resonance, and ringing resonant
       E minor steel-string & twelve-string acoustic guitar arpeggios and chords.
    2. Strictly pure organic acoustic-chamber orchestra: ZERO human vocals/choir, ZERO rock/trap/trailer drums,
       ZERO brass fanfare or electric metal distortion — preserving Track 05C's unmistakable tragic chamber soul!
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from engine.production_intelligence import validate_yue2_style_prompt
from scripts.production.dust_signal_05C_hop1_chamber_duet import (
    DATA_DIR,
    DEFAULT_NEGATIVE_LYRICS_05C,
    OUT_ROOT,
    run_hop_05c,
)
from scripts.production.dust_signal_05C_hop2b_chamber_nocturne import NEGATIVE_STYLE_H2B

H2_WIN_DIR = OUT_ROOT / "03b_hop2b_chamber_nocturne/ost05C_h2b_2_twilight_chamber_duet_ctx320_cfg220_s13212"
PARENT_STEM = "ost05C_h2b_2_twilight_chamber_duet_ctx320_cfg220_s13212"
PARENT_WAV = H2_WIN_DIR / f"{PARENT_STEM}_full.wav"
PARENT_TOK = H2_WIN_DIR / f"{PARENT_STEM}_tokens.csv"
PARENT_LAT = H2_WIN_DIR / f"{PARENT_STEM}_latents.vae"
PARENT_REQ = json.loads((H2_WIN_DIR / f"{PARENT_STEM}_request.json").read_text(encoding="utf-8"))

H3_DIR = OUT_ROOT / "04_hop3_tragic_chamber_climax"
AUD_DIR = Path(
    "/Users/cocteau/.gemini/antigravity/brain/ebc3e188-7892-4bec-80b0-fb3cf59caa03/scratch/audition/dust_signal_05C_h3"
)
for d in (H3_DIR, AUD_DIR):
    d.mkdir(parents=True, exist_ok=True)

TOTAL_PARENT_FRAMES = len([x for x in PARENT_TOK.read_text(encoding="utf-8").strip().split(",") if x.strip()])
START_FRAME = 5471  # 218.84s — exact beat 25.00 bars from 139.92s, right inside peak acoustic + string swell!
STOP_FRAME = TOTAL_PARENT_FRAMES

NEGATIVE_STYLE_H3 = (
    NEGATIVE_STYLE_H2B
    + ", opera choir, choral singing, epic trailer drums, taiko beat, snare roll, brass horn fanfare, electric guitar solo, rock band"
)

STYLE_C_H3_1 = (
    "Pure instrumental monumental dark gothic chamber orchestra and acoustic guitar game soundtrack climax, 76 bpm, E minor, "
    "rising organically from the sweeping low bowed strings and crystalline acoustic guitar arpeggios into a devastatingly tragic symphonic chamber peak, "
    "soaring weeping solo bowed cello leading rich multi-layered dark cellos, mournful violas, and expressive somber violins in sweeping minor counterpoint, "
    "anchored by cavernous bowed contrabass pedal notes and resonant ringing steel-string and twelve-string acoustic guitar chords and arpeggios, "
    "heroic tragic emotional majesty in vast echoing ruined cathedral acoustics, pure organic strings and acoustic guitars, strictly instrumental"
)

STYLE_C_H3_2 = (
    "Pure instrumental heartbreaking dark chamber strings and twelve-string acoustic elegy climax, 76 bpm, E minor, "
    "expanding the surging bowed cello and sparkling fingerpicked acoustic guitar into a lush deeply emotional gothic string ensemble movement, "
    "intertwining passionate weeping solo cello melody, soaring dark viola and low violin counter-melodies, deep resonant contrabass warmth, "
    "and shimmering intricate E minor acoustic guitar arpeggios sweeping through tragic minor cadences, "
    "rich natural studio string ensemble tone and spacious dark ambience, strictly instrumental"
)


def main() -> None:
    for nm, s in [("C_H3_1", STYLE_C_H3_1), ("C_H3_2", STYLE_C_H3_2)]:
        ph = validate_yue2_style_prompt(s)
        print(f"Prompt hygiene {nm}: {ph}", flush=True)
        assert ph["safeForYue2"], ph

    reps = []
    for cid, style, ar_ctx, cfg, seed in [
        ("ost05C_h3_1_monumental_chamber_climax_ctx340_cfg215_s13301", STYLE_C_H3_1, 340, 2.15, 13301),
        ("ost05C_h3_2_soaring_gothic_strings_ctx300_cfg220_s13302", STYLE_C_H3_2, 300, 2.20, 13302),
    ]:
        r = run_hop_05c(
            cid, style, ar_ctx, cfg, seed,
            parent_wav=PARENT_WAV,
            parent_tok=PARENT_TOK,
            parent_lat=PARENT_LAT,
            orig_style=PARENT_REQ["style"],
            orig_lyrics=PARENT_REQ["lyrics"],
            noise_runs=PARENT_REQ["noise_runs"],
            start_frame=START_FRAME,
            stop_frame=STOP_FRAME,
            target_length=2200,  # +88.0s -> ~5:06.84
            earliest=2050,
            longest=2300,
            allow_end=False,
            out_dir=H3_DIR,
            aud_dir=AUD_DIR,
            negative_style=NEGATIVE_STYLE_H3,
            negative_lyrics=DEFAULT_NEGATIVE_LYRICS_05C,
            temperature=0.87,
        )
        reps.append(r)
        print(
            f"  RESULT [{cid}]: dur={r['durationSec']}s (+{r['newSec']}s) | BPM={r['bpm']} | prot={r['protectionPassed']} | "
            f"AI={r['audioIntegrity']} | arc={r['rmsArcDb']} | stems={r['newDemucsStemsDb']} | "
            f"voc1st={r['vocalFirstOverMinus30dBSec']} | lowDrum={r['lowDrumProfile']}",
            flush=True,
        )

    out_json = DATA_DIR / "track05C_hop3_candidates.json"
    out_json.write_text(json.dumps(reps, indent=2), encoding="utf-8")
    print(f"\nSaved {out_json}", flush=True)


if __name__ == "__main__":
    main()
